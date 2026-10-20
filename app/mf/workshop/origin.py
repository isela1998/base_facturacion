"""Origen de las ventas y las deudas: «taller» o «general».

Una venta es del taller si está vinculada a un presupuesto que pertenece a un equipo recibido.
Una deuda (crédito) es del taller si está marcada en `WorkshopCredit`. Todo lo demás es general
(incluido todo lo anterior al módulo de taller).
"""
from mf.workshop.models import BudgetSale

ORIGINS = ('general', 'taller')


def _flag(origin):
    """True si hay que quedarse con lo que NO tiene vínculo de taller (general)."""
    return origin == 'general'


def filter_sales(qs, origin, prefix=''):
    """Filtra ventas (o filas que cuelgan de una venta: `prefix='sale__'`) por origen.
    Con `origin` vacío no filtra."""
    if origin not in ORIGINS:
        return qs
    return qs.filter(**{prefix + 'budget_link__budget__equipment_link__isnull': _flag(origin)})


def filter_credit_rows(qs, origin, prefix='credit__'):
    """Filtra deudas (o filas que cuelgan de una deuda, p. ej. los abonos) por origen."""
    if origin not in ORIGINS:
        return qs
    return qs.filter(**{prefix + 'workshop_credit__isnull': _flag(origin)})


def workshop_sale_ids(sale_ids):
    """Subconjunto de `sale_ids` que son ventas del taller."""
    ids = list(sale_ids)
    if not ids:
        return set()
    return set(BudgetSale.objects.filter(sale_id__in=ids, budget__equipment_link__isnull=False)
               .values_list('sale_id', flat=True))


def workshop_credit_ids():
    from mf.workshop.models import WorkshopCredit
    return set(WorkshopCredit.objects.values_list('credit_id', flat=True))
