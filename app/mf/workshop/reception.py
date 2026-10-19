"""Reglas de negocio de la recepción de equipos.

Está separado de las vistas para que la pantalla solo traduzca la petición y toda
la validación y el guardado (atómico) viva en un único sitio.
"""
import logging
from datetime import datetime, timedelta

from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone

from mf.crud.functions import UserError
from mf.crud.models import Client
from mf.workshop.models import (
    COMPONENT, COMPONENT_STATE_CHOICES, CONDITION, CONDITION_ANSWER_CHOICES,
    EquipmentStatus, EquipmentStatusHistory, EquipmentType, ReceivedEquipment,
    ReceivedEquipmentCheck, Technician)

logger = logging.getLogger(__name__)

INITIAL_STATUS_CODE = 'ingresado'
MAX_FUTURE = timedelta(minutes=5)   # tolerancia por diferencia de relojes
ENTRY_DATE_FORMATS = ('%Y-%m-%dT%H:%M', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%d %H:%M')


def search_clients(term, limit=10):
    """Clientes cuyo nombre o cédula contienen `term` (mínimo 2 caracteres)."""
    term = (term or '').strip()
    if len(term) < 2:
        return []
    query = Q(names__icontains=term) | Q(names__icontains=term.upper()) | Q(ci__icontains=term)
    digits = ''.join(ch for ch in term if ch.isdigit())
    if digits and digits != term:
        query |= Q(ci__icontains=digits)
    return list(Client.objects.filter(query).order_by('names')[:limit])


def client_to_dict(client):
    return {
        'id': client.id,
        'names': client.names,
        'identity': client.identity,
        'ci': client.ci,
        'address': client.address,
        'contact': client.contact,
    }


def previous_equipment(customer_id, limit=20):
    """Equipos que el cliente ya trajo antes (un renglón por tipo + marca + modelo,
    con los datos del ingreso más reciente)."""
    seen, result = set(), []
    qs = (ReceivedEquipment.objects.filter(customer_id=customer_id)
          .select_related('equipment_type').order_by('-entry_date', '-id'))
    for e in qs:
        key = (e.equipment_type_id, e.brand.strip().lower(), e.model.strip().lower())
        if key in seen:
            continue
        seen.add(key)
        result.append({
            'equipment_type': e.equipment_type_id,
            'equipment_type_text': e.equipment_type.description,
            'brand': e.brand,
            'model': e.model,
            'features': e.features,
            'last_entry': timezone.localtime(e.entry_date).strftime('%d/%m/%Y'),
        })
        if len(result) >= limit:
            break
    return result


def types_config():
    """Tipos de equipo activos con los elementos de revisión que se piden de cada uno."""
    config = []
    for t in EquipmentType.objects.filter(status=True).prefetch_related('check_items'):
        items = [
            {'id': i.id, 'description': i.description, 'kind': i.kind}
            for i in t.check_items.all() if i.status
        ]
        config.append({'id': t.id, 'description': t.description, 'items': items})
    return config


def _parse_entry_date(raw):
    raw = (raw or '').strip()
    if not raw:
        raise UserError('Fecha de ingreso: este campo es obligatorio.')
    for fmt in ENTRY_DATE_FORMATS:
        try:
            value = datetime.strptime(raw, fmt)
            break
        except ValueError:
            continue
    else:
        raise UserError('Fecha de ingreso: formato no válido.')
    value = timezone.make_aware(value, timezone.get_current_timezone())
    if value > timezone.now() + MAX_FUTURE:
        raise UserError('Fecha de ingreso: no puede estar en el futuro.')
    return value


def _required_text(data, key, label, max_length=None):
    value = (data.get(key) or '').strip()
    if not value:
        raise UserError('{}: este campo es obligatorio.'.format(label))
    if max_length and len(value) > max_length:
        raise UserError('{}: máximo {} caracteres.'.format(label, max_length))
    return value


def create_reception(user, data):
    """Registra un equipo recibido. `data` es un dict simple (p. ej. request.POST).

    Todo se guarda en una sola transacción: el equipo, sus respuestas de revisión y la
    primera línea del historial. Si algo falla no queda nada a medias. Si llega otra
    vez el mismo `request_token`, devuelve el ingreso ya guardado (no lo duplica).
    """
    token = (data.get('request_token') or '').strip() or None
    if token:
        if len(token) > 36:
            raise UserError('Token de la petición no válido.')
        existing = ReceivedEquipment.objects.filter(request_token=token).first()
        if existing:
            return existing, False

    customer = Client.objects.filter(pk=data.get('customer') or 0).first()
    if not customer:
        raise UserError('Cliente: seleccione o registre un cliente.')

    equipment_type = EquipmentType.objects.filter(pk=data.get('equipment_type') or 0, status=True).first()
    if not equipment_type:
        raise UserError('Tipo de equipo: seleccione un tipo de equipo válido.')

    brand = _required_text(data, 'brand', 'Marca', 100)
    model = _required_text(data, 'model', 'Modelo', 100)
    fault = _required_text(data, 'reported_fault', 'Falla reportada')
    entry_date = _parse_entry_date(data.get('entry_date'))

    technician = None
    if (data.get('technician') or '').strip():
        technician = Technician.objects.filter(pk=data.get('technician'), status=True).first()
        if not technician:
            raise UserError('Técnico: seleccione un técnico válido.')

    # Respuestas de revisión: una por cada elemento activo del tipo, sin excepción
    items = [i for i in equipment_type.check_items.all() if i.status]
    checks, missing = [], []
    for item in items:
        value = (data.get('check_{}'.format(item.id)) or '').strip()
        valid = dict(COMPONENT_STATE_CHOICES if item.kind == COMPONENT else CONDITION_ANSWER_CHOICES)
        if value not in valid:
            missing.append(item.description)
            continue
        checks.append((item, value))
    if missing:
        raise UserError('Revisión del equipo: falta responder {}.'.format(', '.join(missing)))

    status = EquipmentStatus.objects.filter(code=INITIAL_STATUS_CODE, status=True).first()
    if not status:
        raise UserError('El estado inicial «Ingresado» no existe o está desactivado.')

    try:
        equipment = _save_reception(
            user, customer, equipment_type, brand, model, fault, entry_date, technician, status, checks, token, data)
    except IntegrityError:
        # Dos peticiones idénticas a la vez: la otra ya lo guardó
        existing = ReceivedEquipment.objects.filter(request_token=token).first() if token else None
        if existing:
            return existing, False
        raise
    logger.info('[workshop.reception] OK recepcion=%s cliente=%s tipo=%s usuario=%s',
                equipment.pk, customer.pk, equipment_type.pk, user)
    return equipment, True


def _save_reception(user, customer, equipment_type, brand, model, fault, entry_date, technician, status,
                    checks, token, data):
    with transaction.atomic():
        equipment = ReceivedEquipment.objects.create(
            customer=customer,
            equipment_type=equipment_type,
            brand=brand,
            model=model,
            features=(data.get('features') or '').strip(),
            entry_date=entry_date,
            reported_fault=fault,
            internal_notes=(data.get('internal_notes') or '').strip(),
            accessories=(data.get('accessories') or '').strip(),
            technician=technician,
            current_status=status,
            user=user,
            request_token=token,
        )
        ReceivedEquipmentCheck.objects.bulk_create([
            ReceivedEquipmentCheck(
                equipment=equipment, check_item=item, item_description=item.description,
                kind=item.kind, value=value)
            for item, value in checks
        ])
        EquipmentStatusHistory.objects.create(
            equipment=equipment, from_status=None, to_status=status, user=user,
            comments='Recepción registrada')
    return equipment
