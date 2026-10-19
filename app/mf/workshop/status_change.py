"""Cambio de estado de un equipo recibido.

Toda la regla vive aquí: la pantalla solo muestra las opciones y envía la elección.
El servidor vuelve a validar todo con las reglas de transición vigentes.
"""
import logging

from django.db import transaction

from mf.crud.functions import UserError
from mf.workshop.models import EquipmentStatusHistory, ReceivedEquipment, Technician
from mf.workshop.services import allowed_transitions

logger = logging.getLogger(__name__)

MAX_COMMENT = 1000


def available_options(equipment):
    """Cambios que se pueden ofrecer hoy: las reglas vigentes que NO son una entrega.

    La entrega al cliente (estado final, con resultado, nota y regla de factura) se
    registra en su propia pantalla en una etapa posterior.
    """
    return [t for t in allowed_transitions(equipment.current_status) if not t.to_status.is_final_status]


def _technician_label(technician):
    return technician.name if technician else 'sin asignar'


def change_status(user, equipment_id, data):
    """Cambia el estado de un equipo y registra el historial, todo en una transacción.

    `data`: to_status (id), from_status (el estado que el usuario vio en pantalla),
    comments (opcional) y technician (opcional; vacío = no cambiar).
    """
    comments = (data.get('comments') or '').strip()
    if len(comments) > MAX_COMMENT:
        raise UserError('Comentario: máximo {} caracteres.'.format(MAX_COMMENT))
    to_id, from_id = str(data.get('to_status') or '').strip(), str(data.get('from_status') or '').strip()
    if not to_id.isdigit():
        raise UserError('Nuevo estado: seleccione el estado al que pasa el equipo.')

    with transaction.atomic():
        # Se bloquea SOLO la fila del equipo. No se usa select_related aquí: el técnico es opcional
        # (LEFT JOIN) y PostgreSQL no permite FOR UPDATE sobre el lado nulable de un join.
        equipment = ReceivedEquipment.objects.select_for_update().get(pk=equipment_id)
        current = equipment.current_status

        # Otra persona (u otra pestaña) pudo cambiarlo mientras este diálogo estaba abierto
        if from_id != str(current.pk):
            raise UserError(
                'El estado del equipo cambió mientras tanto (ahora es «{}»). Actualice y vuelva a intentarlo.'.format(current))

        rules = allowed_transitions(current)
        rule = next((r for r in rules if str(r.to_status_id) == to_id), None)
        if rule is None:
            raise UserError('Ese cambio de estado no está permitido desde «{}».'.format(current))
        if rule.to_status.is_final_status:
            raise UserError('La entrega al cliente se registra con la acción «Entregar», que se habilita en una etapa posterior.')

        note = []
        new_technician = equipment.technician
        tech_raw = str(data.get('technician') or '').strip()
        if tech_raw:
            if not tech_raw.isdigit():
                raise UserError('Técnico: seleccione un técnico válido.')
            if str(equipment.technician_id or '') != tech_raw:
                new_technician = Technician.objects.filter(pk=tech_raw, status=True).first()
                if not new_technician:
                    raise UserError('Técnico: seleccione un técnico válido.')
                note.append('Técnico: {} → {}'.format(_technician_label(equipment.technician), new_technician.name))
                equipment.technician = new_technician

        equipment.current_status = rule.to_status
        equipment.save(update_fields=['current_status', 'technician', 'updated_at'])
        EquipmentStatusHistory.objects.create(
            equipment=equipment, from_status=current, to_status=rule.to_status, user=user,
            comments='\n'.join(filter(None, [comments, ' · '.join(note)])))
    logger.info('[workshop.status] OK equipo=%s %s -> %s usuario=%s', equipment.pk, current.code, rule.to_status.code, user)
    return equipment
