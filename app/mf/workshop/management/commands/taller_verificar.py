"""Verifica la coherencia de los datos del módulo de taller (solo lectura: no modifica nada).

Uso:  python manage.py taller_verificar

Sale con código 1 si encuentra ERRORES (datos que no deberían existir). Los AVISOS son situaciones
posibles pero que conviene revisar (por ejemplo, un equipo entregado como «Reparado» cuya factura
se anuló después).
"""
from django.core.management.base import BaseCommand
from django.db.models import Count, Q

from mf.crud.models import Credit, DetCredit, Sale
from mf.workshop.models import (
    RESULT_REPAIRED, BudgetSale, EquipmentBudget, EquipmentStatusHistory, ReceivedEquipment, WorkshopCredit)

ANNULLED = 2


def _ids(qs, limit=15):
    ids = list(qs.values_list('pk', flat=True)[:limit + 1])
    return ids[:limit], len(ids) > limit


class Command(BaseCommand):
    help = 'Verifica la coherencia de los datos del taller (solo lectura).'

    def handle(self, *args, **options):
        errors, warnings = [], []

        def report(bucket, title, qs):
            ids, more = _ids(qs)
            if ids:
                bucket.append('{}: {}{}'.format(title, ', '.join(map(str, ids)), ' …' if more else ''))

        # --- ERRORES ---
        report(errors, 'Equipos en estado final sin resultado o sin fecha de entrega (N° de recepción)',
               ReceivedEquipment.objects.filter(current_status__is_final_status=True).filter(
                   Q(delivery_result='') | Q(delivered_at__isnull=True)))
        report(errors, 'Equipos con resultado o fecha de entrega pero que NO están en estado final',
               ReceivedEquipment.objects.filter(current_status__is_final_status=False).exclude(delivery_result='')
               | ReceivedEquipment.objects.filter(current_status__is_final_status=False, delivered_at__isnull=False))
        dup = (BudgetSale.objects.exclude(sale__status=ANNULLED).values('budget_id')
               .annotate(n=Count('id')).filter(n__gt=1))
        if dup:
            errors.append('Presupuestos con MÁS DE UNA factura vigente (id de presupuesto): {}'.format(
                ', '.join(str(d['budget_id']) for d in dup[:15])))
        last = {}
        for h in EquipmentStatusHistory.objects.order_by('id').values('equipment_id', 'to_status_id'):
            last[h['equipment_id']] = h['to_status_id']
        bad = [e.pk for e in ReceivedEquipment.objects.only('id', 'current_status_id')
               if last.get(e.pk) is not None and last[e.pk] != e.current_status_id]
        if bad:
            errors.append('Equipos cuyo último movimiento del historial no coincide con su estado actual: {}'.format(
                ', '.join(map(str, bad[:15]))))
        report(errors, 'Equipos sin ningún movimiento en el historial',
               ReceivedEquipment.objects.filter(history__isnull=True))
        workshop_debt_sales = (DetCredit.objects.filter(operation='+', sale__budget_link__budget__equipment_link__isnull=False)
                               .exclude(credit__workshop_credit__isnull=False))
        report(errors, 'Ventas a crédito del taller registradas en una deuda GENERAL (id de detalle de crédito)', workshop_debt_sales)
        general_debt_sales = (DetCredit.objects.filter(operation='+', credit__workshop_credit__isnull=False)
                              .exclude(sale__budget_link__budget__equipment_link__isnull=False))
        report(errors, 'Ventas generales registradas en una deuda del TALLER (id de detalle de crédito)', general_debt_sales)
        report(errors, 'Deudas (créditos) con saldo negativo', Credit.objects.filter(totalDebt__lt=0))
        two = (WorkshopCredit.objects.values('credit__client_id').annotate(n=Count('id')).filter(n__gt=1))
        if two:
            errors.append('Clientes con más de una deuda del taller (id de cliente): {}'.format(
                ', '.join(str(d['credit__client_id']) for d in two[:15])))

        # --- AVISOS ---
        report(warnings, 'Equipos entregados como «Reparado» SIN factura vigente (la factura se anuló después) (N° de recepción)',
               ReceivedEquipment.objects.filter(delivery_result=RESULT_REPAIRED).exclude(
                   budget_link__budget__sale_links__sale__status__in=[0, 1]))
        report(warnings, 'Presupuestos de equipos entregados cuya venta vinculada está anulada y nunca se refacturó (id de presupuesto)',
               EquipmentBudget.objects.filter(equipment__current_status__is_final_status=True, budget__sale_links__sale__status=ANNULLED)
               .exclude(budget__sale_links__sale__status__in=[0, 1]).values('budget_id'))
        report(warnings, 'Ventas del taller anuladas sin motivo registrado (id de venta)',
               Sale.objects.filter(status=ANNULLED, budget_link__budget__equipment_link__isnull=False, cancel_reason__in=['', None]))

        total = ReceivedEquipment.objects.count()
        self.stdout.write('Equipos: {} · Presupuestos de equipos: {} · Facturas de presupuestos: {} · Deudas del taller: {}'.format(
            total, EquipmentBudget.objects.count(), BudgetSale.objects.count(), WorkshopCredit.objects.count()))
        for w in warnings:
            self.stdout.write(self.style.WARNING('AVISO: ' + w))
        for e in errors:
            self.stdout.write(self.style.ERROR('ERROR: ' + e))
        if errors:
            raise SystemExit(1)
        self.stdout.write(self.style.SUCCESS('Sin errores de coherencia.' + (' Hay avisos para revisar.' if warnings else '')))
