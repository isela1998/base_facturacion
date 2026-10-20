"""Entrega del equipo al cliente (estado final «Entregado»).

Las opciones de entrega son las reglas de transición vigentes cuyo destino es el estado final; cada
regla indica con qué resultado. «Reparado» exige que el equipo tenga un presupuesto con factura
vigente (no anulada) del mismo cliente; los demás resultados no.
"""
import logging

from django.db import transaction
from django.utils import timezone

from mf.crud.functions import UserError
from mf.workshop import invoicing
from mf.workshop.models import (
    DELIVERY_RESULT_CHOICES, RESULT_REPAIRED, EquipmentBudget, EquipmentStatusHistory, ReceivedEquipment)
from mf.workshop.services import allowed_transitions

logger = logging.getLogger(__name__)

MAX_COMMENT = 1000
RESULT_LABELS = dict(DELIVERY_RESULT_CHOICES)


def delivery_rules(equipment):
    """Reglas de entrega ofrecidas hoy para el equipo (destino final, con su resultado)."""
    return [t for t in allowed_transitions(equipment.current_status)
            if t.to_status.is_final_status and t.delivery_result]


def invoice_status(equipment):
    """Estado de la factura que exige «Reparado»: (cumple, mensaje, factura vigente o None)."""
    link = EquipmentBudget.objects.select_related('budget').filter(equipment=equipment).first()
    if link is None:
        return False, 'El equipo no tiene presupuesto: para entregarlo como «Reparado» debe estar facturado.', None
    sale_link = invoicing.active_link(link.budget)
    if sale_link is None:
        return False, 'El presupuesto N° {} aún no está facturado (o su factura fue anulada).'.format(link.budget.budget_number), None
    sale = sale_link.sale
    if sale.client_id != equipment.customer_id:
        return False, 'La factura N° {} es de otro cliente distinto al del equipo.'.format(sale.invoice_number), None
    return True, 'Factura N° {} vigente.'.format(sale.invoice_number), sale


def options(equipment):
    """Opciones para la pantalla: resultado, si exige factura y si hoy se cumple."""
    out = []
    for rule in delivery_rules(equipment):
        item = {'result': rule.delivery_result, 'label': RESULT_LABELS.get(rule.delivery_result, rule.delivery_result),
                'requires_invoice': rule.delivery_result == RESULT_REPAIRED, 'invoice_ok': True, 'note': ''}
        if item['requires_invoice']:
            item['invoice_ok'], item['note'], _ = invoice_status(equipment)
        out.append(item)
    return out


def deliver(user, equipment_id, data):
    """Registra la entrega: estado final, resultado, fecha e historial, en una sola transacción.

    `data`: from_status (el estado que el usuario vio), delivery_result y comments (opcional).
    """
    comments = (data.get('comments') or '').strip()
    if len(comments) > MAX_COMMENT:
        raise UserError('Comentario: máximo {} caracteres.'.format(MAX_COMMENT))
    result = str(data.get('delivery_result') or '').strip()
    if result not in RESULT_LABELS:
        raise UserError('Resultado de la entrega: seleccione una opción.')
    from_id = str(data.get('from_status') or '').strip()

    with transaction.atomic():
        # Solo se bloquea la fila del equipo (sin joins; el técnico es opcional).
        equipment = ReceivedEquipment.objects.select_for_update().filter(pk=equipment_id).first()
        if equipment is None:
            raise UserError('El equipo no existe.')
        current = equipment.current_status
        if current.is_final_status:
            raise UserError('Este equipo ya fue entregado.')
        if from_id != str(current.pk):
            raise UserError(
                'El estado del equipo cambió mientras tanto (ahora es «{}»). Actualice y vuelva a intentarlo.'.format(current))

        rule = next((r for r in delivery_rules(equipment) if r.delivery_result == result), None)
        if rule is None:
            raise UserError('Esa entrega no está permitida desde «{}».'.format(current))

        note = ''
        if result == RESULT_REPAIRED:
            ok, message, sale = invoice_status(equipment)
            if not ok:
                raise UserError('No se puede entregar como «Reparado»: {}'.format(message))
            note = 'Factura N° {}'.format(sale.invoice_number)

        now = timezone.now()
        equipment.current_status = rule.to_status
        equipment.delivery_result = result
        equipment.delivered_at = now
        equipment.save(update_fields=['current_status', 'delivery_result', 'delivered_at', 'updated_at'])
        EquipmentStatusHistory.objects.create(
            equipment=equipment, from_status=current, to_status=rule.to_status, delivery_result=result, user=user,
            comments='\n'.join(filter(None, [comments, note])))
    logger.info('[workshop.delivery] OK equipo=%s resultado=%s usuario=%s', equipment.pk, result, user)
    return equipment
