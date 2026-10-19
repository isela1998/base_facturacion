"""Presupuesto de un equipo recibido.

Crea un `Budget` normal (con sus `DetBudget`) del cliente del equipo y lo vincula al equipo.
No descuenta stock: eso lo hace solo la factura. Los precios salen del producto en el servidor.
"""
import logging
from decimal import Decimal, InvalidOperation

from django.db import connection, transaction
from django.db.models import Q

from mf.crud.functions import UserError, require_dollar_rate
from mf.crud.models import Budget, DetBudget, Dolar, Product
from mf.crud.views.sale.views import BUDGET_LOCK_KEY
from mf.workshop.models import EquipmentBudget, ReceivedEquipment

logger = logging.getLogger(__name__)

MAX_LINES = 50
MAX_QUANTITY = Decimal('9999')
CENT = Decimal('0.01')


def search_products(term):
    """Productos activos que coinciden con el texto (nombre, marca o código)."""
    term = (term or '').strip()
    if len(term) < 2:
        return []
    qs = Product.objects.filter(status=1).filter(
        Q(product__icontains=term) | Q(brand__icontains=term) | Q(code__icontains=term)
    ).order_by('product')[:30]
    return [{
        'id': p.pk, 'code': p.code, 'name': '{} {}'.format(p.brand, p.product).strip(),
        'price': format(p.price_dl, '.2f'), 'stock': float(p.quantity),
    } for p in qs]


def _next_budget_number():
    # Mismo candado que usa la venta al numerar presupuestos: nunca se repite el número.
    if connection.vendor == 'postgresql':
        with connection.cursor() as cursor:
            cursor.execute('SELECT pg_advisory_xact_lock(%s)', [BUDGET_LOCK_KEY])
    for value in Budget.objects.order_by('-id').values_list('budget_number', flat=True)[:50]:
        if str(value).strip().isdigit():
            return '{:0>8}'.format(int(value) + 1)
    if not Budget.objects.exists():
        return '{:0>8}'.format(1)
    raise UserError('No se pudo determinar el siguiente número de presupuesto.')


def _decimal(value, label):
    try:
        number = Decimal(str(value).strip().replace(',', '.'))
    except (InvalidOperation, AttributeError):
        raise UserError('{}: valor no válido.'.format(label))
    if not number.is_finite():
        raise UserError('{}: valor no válido.'.format(label))
    return number


def equipment_text(equipment):
    return 'Equipo N° {}: {} {} {}'.format(
        equipment.pk, equipment.equipment_type, equipment.brand, equipment.model)[:250]


def create_budget(user, equipment_id, lines, discount):
    """Crea el presupuesto del equipo. `lines`: lista de {id, quantity}. Devuelve el `EquipmentBudget`."""
    if not isinstance(lines, list) or not lines:
        raise UserError('Agregue al menos un producto o servicio al presupuesto.')
    if len(lines) > MAX_LINES:
        raise UserError('El presupuesto admite hasta {} líneas.'.format(MAX_LINES))
    discount = _decimal(discount or 0, 'Descuento')
    if discount < 0:
        raise UserError('El descuento no puede ser negativo.')

    parsed, seen = [], set()
    for line in lines:
        pid = str(line.get('id') if isinstance(line, dict) else '').strip()
        if not pid.isdigit():
            raise UserError('Hay una línea sin producto.')
        if pid in seen:
            raise UserError('Un producto está repetido; ajuste su cantidad en una sola línea.')
        seen.add(pid)
        qty = _decimal(line.get('quantity'), 'Cantidad')
        if qty <= 0 or qty > MAX_QUANTITY or qty != qty.quantize(CENT):
            raise UserError('Cantidad no válida (mayor que 0, máximo 9999, hasta 2 decimales).')
        parsed.append((int(pid), qty))

    with transaction.atomic():
        # Solo se bloquea la fila del equipo (sin joins): dos clics seguidos no crean dos presupuestos.
        equipment = ReceivedEquipment.objects.select_for_update().filter(pk=equipment_id).first()
        if equipment is None:
            raise UserError('El equipo no existe.')
        if equipment.current_status.is_final_status:
            raise UserError('El equipo ya fue entregado: no se le puede crear un presupuesto.')
        if EquipmentBudget.objects.filter(equipment=equipment).exists():
            raise UserError('Este equipo ya tiene un presupuesto.')

        products = {p.pk: p for p in Product.objects.filter(pk__in=[p for p, _ in parsed], status=1)}
        if len(products) != len(parsed):
            raise UserError('Alguno de los productos ya no existe o fue desactivado. Actualice la pantalla.')

        rate = require_dollar_rate(Dolar.objects.get(pk=1).dolar)
        rate = Decimal(str(rate))
        details = [(products[pid], qty, products[pid].price_dl, (products[pid].price_dl * qty).quantize(CENT))
                   for pid, qty in parsed]
        subtotal = sum((d[3] for d in details), Decimal('0'))
        if discount > subtotal:
            raise UserError('El descuento no puede ser mayor que el subtotal ({}).'.format(subtotal))

        budget = Budget.objects.create(
            user=user.username, budget_number=_next_budget_number(), client_id=equipment.customer_id,
            subtotal=subtotal, discount=discount, total=subtotal - discount, rate=rate,
            description=equipment_text(equipment))
        for product, qty, price, total in details:
            DetBudget.objects.create(budget=budget, prod=product, price=price, quantity=qty, total=total, rate=rate)
        link = EquipmentBudget.objects.create(equipment=equipment, budget=budget, user=user)
    logger.info('[workshop.budget] OK equipo=%s presupuesto=%s usuario=%s líneas=%s',
                equipment_id, budget.pk, user, len(details))
    return link
