"""Listado de equipos recibidos: filtros, tarjetas de resumen y serialización."""
from datetime import datetime

from django.db.models import Count, Q
from django.urls import reverse
from django.utils import timezone

from mf.crud.functions import UserError
from mf.workshop.models import EquipmentStatus, EquipmentStatusTransition, ReceivedEquipment

MAX_ROWS = 1000   # el listado devuelve como máximo los más recientes; para ver otros hay que filtrar
REPAIR_CODES = ('en_cola', 'en_proceso', 'en_espera_repuesto')


def parse_date(raw, label):
    raw = (raw or '').strip()
    if not raw:
        return None
    try:
        return datetime.strptime(raw, '%Y-%m-%d').date()
    except ValueError:
        raise UserError('{}: fecha no válida.'.format(label))


def format_ci(ci):
    """17333444 -> 17.333.444 (solo si es numérica; si no, se muestra tal cual)."""
    ci = (ci or '').strip()
    return '{:,}'.format(int(ci)).replace(',', '.') if ci.isdigit() else ci


def filter_equipment(data):
    """Equipos filtrados por rango de fecha de ingreso, estado y cliente (nombre o cédula).
    Los más recientes primero."""
    date_from = parse_date(data.get('date_from'), 'Desde')
    date_to = parse_date(data.get('date_to'), 'Hasta')
    if date_from and date_to and date_from > date_to:
        raise UserError('La fecha «Desde» no puede ser posterior a «Hasta».')

    qs = ReceivedEquipment.objects.select_related('customer', 'equipment_type', 'current_status')
    if date_from:
        qs = qs.filter(entry_date__date__gte=date_from)
    if date_to:
        qs = qs.filter(entry_date__date__lte=date_to)

    status = (data.get('status') or '').strip()
    if status:
        if not status.isdigit() or not EquipmentStatus.objects.filter(pk=status).exists():
            raise UserError('Estado: seleccione un estado válido.')
        qs = qs.filter(current_status_id=status)

    term = (data.get('customer') or '').strip()
    if term:
        # También en mayúsculas: los nombres se guardan en mayúsculas y, según la configuración
        # regional de la base, «pérez» podría no encontrar «PÉREZ».
        query = (Q(customer__names__icontains=term) | Q(customer__names__icontains=term.upper())
                 | Q(customer__ci__icontains=term))
        digits = ''.join(ch for ch in term if ch.isdigit())
        if digits and digits != term:
            query |= Q(customer__ci__icontains=digits)
        qs = qs.filter(query)
    return qs.order_by('-entry_date', '-id')


def kpis():
    """Contadores de las tarjetas (sobre todos los equipos, sin filtros)."""
    now = timezone.localtime()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    next_month = (month_start.replace(year=month_start.year + 1, month=1)
                  if month_start.month == 12 else month_start.replace(month=month_start.month + 1))
    return ReceivedEquipment.objects.aggregate(
        ingresados=Count('id', filter=Q(current_status__code='ingresado')),
        en_reparacion=Count('id', filter=Q(current_status__code__in=REPAIR_CODES)),
        listos=Count('id', filter=Q(current_status__code='listo_entrega')),
        entregados_mes=Count('id', filter=Q(
            current_status__code='entregado', delivered_at__gte=month_start, delivered_at__lt=next_month)),
    )


def deliverable_statuses():
    """Ids de los estados desde los que hoy existe alguna regla de entrega vigente."""
    return set(EquipmentStatusTransition.objects.filter(
        status=True, from_status__status=True, to_status__status=True, to_status__is_final_status=True,
    ).exclude(delivery_result='').values_list('from_status_id', flat=True))


def serialize(e, deliverable=frozenset()):
    entry = timezone.localtime(e.entry_date)
    return {
        'id': e.pk,
        'entry_date': entry.strftime('%d/%m/%Y'),
        'entry_sort': entry.strftime('%Y%m%d%H%M'),
        'customer': e.customer.names,
        'customer_ci': '{}-{}'.format(e.customer.identity, format_ci(e.customer.ci)),
        'equipment_type': e.equipment_type.description,
        'brand_model': '{} {}'.format(e.brand, e.model).strip(),
        'reported_fault': e.reported_fault,
        'status_code': e.current_status.code,
        'status': e.current_status.description,
        'detail_url': reverse('workshop:equipment_detail', args=[e.pk]),
        'receipt_url': reverse('workshop:reception_receipt', args=[e.pk]),
        'can_deliver': e.current_status_id in deliverable and not e.current_status.is_final_status,
        'delivery_note_url': reverse('workshop:delivery_note', args=[e.pk]) if e.current_status.is_final_status else '',
    }


def search(data):
    """Resultado del listado: filas (máx. MAX_ROWS), total que coincide y si se recortó."""
    qs = filter_equipment(data)
    total = qs.count()
    deliverable = deliverable_statuses()
    rows = [serialize(e, deliverable) for e in qs[:MAX_ROWS]]
    return {'rows': rows, 'total': total, 'truncated': total > MAX_ROWS, 'max_rows': MAX_ROWS}
