"""Facturar un presupuesto.

La venta se registra con el mismo código de siempre (`SaleCreateView.addSale`); este módulo solo
aporta lo que es propio del presupuesto: validarlo, entregar sus líneas y precios (el servidor no
confía en lo que muestre el navegador) y crear el vínculo presupuesto–venta, dentro de la misma
transacción de la venta.
"""
import json
import logging
from collections import namedtuple
from decimal import Decimal

from mf.crud.functions import UserError
from mf.crud.models import Budget, Credit, Product
from mf.workshop.models import BudgetSale, EquipmentBudget, WorkshopCredit

logger = logging.getLogger(__name__)

STATUS_ANNULLED = 2   # Sale.status de una venta anulada

Plan = namedtuple('Plan', 'budget client_id sales prices workshop')


def active_link(budget):
    """Vínculo con la venta vigente (no anulada) del presupuesto, o None."""
    return (BudgetSale.objects.select_related('sale')
            .filter(budget=budget).exclude(sale__status=STATUS_ANNULLED).first())


def active_invoices(budget_ids):
    """{id de presupuesto: N° de factura vigente} para los presupuestos indicados."""
    rows = (BudgetSale.objects.filter(budget_id__in=list(budget_ids)).exclude(sale__status=STATUS_ANNULLED)
            .values_list('budget_id', 'sale__invoice_number'))
    return dict(rows)


def _already_invoiced_error(link):
    return UserError('Este presupuesto ya fue facturado (factura N° {}). Si se anula esa factura, '
                     'podrá volver a facturarlo.'.format(link.sale.invoice_number))


def _check_lines(budget):
    details = list(budget.detbudget_set.select_related('prod').order_by('id'))
    if not details:
        raise UserError('El presupuesto no tiene líneas.')
    for d in details:
        if d.prod.status != 1:
            raise UserError('El producto «{} {}» ya no está disponible. Edite el presupuesto para quitarlo.'.format(
                d.prod.brand, d.prod.product))
    return details


def _pk(budget_id):
    text = str(budget_id).strip()
    return int(text) if text.isdigit() else 0


def plan_for(budget_id):
    """Dentro de la transacción de la venta: bloquea el presupuesto, comprueba que se pueda facturar
    y devuelve lo que la venta debe usar (cliente, descuento, total, líneas y precios del presupuesto)."""
    budget = Budget.objects.select_for_update().filter(pk=_pk(budget_id)).first()
    if budget is None:
        raise UserError('El presupuesto no existe.')
    link = active_link(budget)
    if link is not None:
        raise _already_invoiced_error(link)
    details = _check_lines(budget)
    sales = {
        'discount': budget.discount, 'total': budget.total,
        'products': [{'id': d.prod_id, 'quantity': d.quantity} for d in details],
    }
    workshop = EquipmentBudget.objects.filter(budget=budget).exists()
    return Plan(budget, budget.client_id, sales, {d.prod_id: d.price for d in details}, workshop)


def credits(workshop):
    """Deudas del taller (`workshop=True`) o generales (`False`). Cada cliente puede tener una de cada."""
    return Credit.objects.filter(workshop_credit__isnull=not workshop)


def mark_credit(credit):
    """Marca una deuda recién creada como del taller."""
    WorkshopCredit.objects.create(credit=credit)


def link(plan, sale, user):
    BudgetSale.objects.create(budget=plan.budget, sale=sale, user=user)
    logger.info('[workshop.invoicing] OK presupuesto=%s venta=%s factura=%s usuario=%s',
                plan.budget.pk, sale.pk, sale.invoice_number, user)


def check_can_invoice(budget_id):
    """Comprobación (sin bloqueo) para abrir la pantalla de facturación. Devuelve el presupuesto."""
    budget = Budget.objects.select_related('client').filter(pk=_pk(budget_id)).first()
    if budget is None:
        raise UserError('El presupuesto no existe.')
    existing = active_link(budget)
    if existing is not None:
        raise _already_invoiced_error(existing)
    _check_lines(budget)
    return budget


def _js(value):
    """JSON seguro para incrustarlo dentro de un <script>."""
    return json.dumps(value).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')


def sale_context(budget):
    """Datos que la pantalla de venta necesita para facturar este presupuesto."""
    from mf.crud.functions import get_dollar
    rate = Decimal(str(get_dollar().get('dolar1') or 0))
    items, shortages, price_changes = [], [], []
    for d in budget.detbudget_set.select_related('prod__category', 'prod__type_product').order_by('id'):
        p = d.prod
        item = p.toJSON()
        item['price_dl'] = format(d.price, '.2f')                       # precio del presupuesto
        item['price_bs'] = format(d.price * rate, '.4f')                # lo que la pantalla usa para sumar
        item['quantity'] = float(d.quantity)
        item['subtotal'] = 0.0
        item['initial'] = float(max(p.quantity, d.quantity))
        item['text'] = '{} {}'.format(p.brand, p.product)
        if p.price_dl != d.price:
            item['price_note'] = 'Precio actual del producto: $ {}'.format(format(p.price_dl, '.2f'))
            price_changes.append('{} {} (presupuesto $ {}, hoy $ {})'.format(
                p.brand, p.product, format(d.price, '.2f'), format(p.price_dl, '.2f')))
        if p.quantity < d.quantity:
            shortages.append('{} {} (necesita {}, hay {})'.format(
                p.brand, p.product, format(d.quantity, 'f'), format(p.quantity, 'f')))
        items.append(item)
    client = budget.client
    return {
        'budget': budget,
        'det': _js(items),
        'cli': {'id': client.pk, 'names': client.names, 'ci': '{}-{}'.format(client.identity, client.ci)},
        'budget_discount': format(budget.discount, '.2f'),
        'shortages': shortages,
        'price_changes': price_changes,
    }
