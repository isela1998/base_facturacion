import json
import logging

from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404
from django.template.loader import get_template
from django.urls import reverse, reverse_lazy
from django.views.generic import TemplateView, View
from xhtml2pdf import pisa

from mf.crud.functions import UserError, ValidatePermissions, error_message, getCompanyData, log_error
from mf.crud.models import Budget
from mf.workshop import budget, invoicing
from mf.workshop.mixins import WorkshopAccessMixin, WorkshopContextMixin
from mf.workshop.models import EquipmentBudget, ReceivedEquipment
from mf.workshop.views_reception import ReceptionReceiptPdfView

logger = logging.getLogger(__name__)


class EquipmentBudgetView(WorkshopAccessMixin, WorkshopContextMixin, TemplateView):
    """Presupuesto de un equipo: si no existe, se arma aquí; si existe, se muestra."""
    template_name = 'workshop/budget.html'

    def get_equipment(self, pk):
        return get_object_or_404(
            ReceivedEquipment.objects.select_related('customer', 'equipment_type', 'current_status'), pk=pk)

    def post(self, request, pk):
        data = {}
        try:
            action = request.POST['action']
            if action == 'products':
                data = {'products': budget.search_products(request.POST.get('term'))}
            elif action == 'save':
                try:
                    lines = json.loads(request.POST.get('lines') or '[]')
                except ValueError:
                    raise UserError('Los datos del presupuesto no son válidos.')
                link = budget.create_budget(request.user, pk, lines, request.POST.get('discount'))
                data = {'budget_id': link.budget_id}
            else:
                data = {'error': 'Ha ocurrido un error'}
        except Exception as e:
            log_error(logger, e, '[%s] error en acción=%s equipo=%s usuario=%s',
                      __name__, request.POST.get('action'), pk, request.user)
            data = {'error': error_message(e)}
        return JsonResponse(data)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        equipment = self.get_equipment(kwargs['pk'])
        link = EquipmentBudget.objects.select_related('budget__client').filter(equipment=equipment).first()
        context.update(self.base_context())
        context['title'] = 'Presupuesto del equipo N° {}'.format(equipment.pk)
        context['list_url'] = reverse_lazy('workshop:equipment_list')
        context['equipment'] = equipment
        context['link'] = link
        context['details'] = link.budget.detbudget_set.select_related('prod') if link else []
        context['is_final'] = equipment.current_status.is_final_status
        context['edit_block'] = budget.edit_block_reason(link.budget) if link else None
        context['invoice_link'] = invoicing.active_link(link.budget) if link else None
        return context


class EquipmentBudgetPdfView(ReceptionReceiptPdfView):
    """PDF del presupuesto del equipo (usa la misma plantilla de los presupuestos de ventas)."""

    def get(self, request, pk):
        link = get_object_or_404(EquipmentBudget.objects.select_related('budget__client'), equipment_id=pk)
        try:
            html = get_template('budget/budget.html').render({
                'sale': link.budget, 'comp': getCompanyData(), 'icon': self.logo_uri(),
            })
            response = HttpResponse(content_type='application/pdf')
            status = pisa.CreatePDF(html, dest=response, link_callback=self.link_callback)
            if status.err:
                raise RuntimeError('xhtml2pdf devolvió {} error(es)'.format(status.err))
            return response
        except Exception as e:
            log_error(logger, e, '[%s] error generando PDF presupuesto equipo=%s usuario=%s', __name__, pk, request.user)
            messages.error(request, 'No se pudo generar el PDF. Intenta de nuevo o avisa al administrador.')
        return HttpResponseRedirect(reverse('workshop:equipment_budget', args=[pk]))


class BudgetEditView(WorkshopAccessMixin, WorkshopContextMixin, TemplateView):
    """Edición de un presupuesto (del taller o de ventas): líneas, cantidades y descuento."""
    template_name = 'workshop/budget_edit.html'

    def get_budget(self, pk):
        return get_object_or_404(Budget.objects.select_related('client'), pk=pk)

    def check_access(self, budget):
        """Los presupuestos de un equipo siguen la regla abierta del taller; los demás exigen
        el permiso de cambiar presupuestos (o ser superusuario), como el resto del sistema."""
        if EquipmentBudget.objects.filter(budget=budget).exists() or self.request.user.is_superuser:
            return
        if not ValidatePermissions(['change_budget'], self.request.user.groups.first()):
            raise PermissionDenied

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            self.check_access(self.get_budget(kwargs['pk']))
        return super().dispatch(request, *args, **kwargs)

    def post(self, request, pk):
        try:
            action = request.POST['action']
            if action == 'products':
                data = {'products': budget.search_products(request.POST.get('term'))}
            elif action == 'update':
                try:
                    lines = json.loads(request.POST.get('lines') or '[]')
                except ValueError:
                    raise UserError('Los datos del presupuesto no son válidos.')
                done = budget.update_budget(request.user, pk, lines, request.POST.get('discount'), request.POST.get('version'))
                data = {'budget_id': done.pk}
            else:
                data = {'error': 'Ha ocurrido un error'}
        except Exception as e:
            log_error(logger, e, '[%s] error en acción=%s presupuesto=%s usuario=%s',
                      __name__, request.POST.get('action'), pk, request.user)
            data = {'error': error_message(e)}
        return JsonResponse(data)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        obj = self.get_budget(kwargs['pk'])
        link = EquipmentBudget.objects.select_related('equipment').filter(budget=obj).first()
        context.update(self.base_context())
        context['title'] = 'Editar presupuesto N° {}'.format(obj.budget_number)
        context['list_url'] = reverse_lazy('crud:budget_list')
        context['obj'] = obj
        context['link'] = link
        context['block_reason'] = budget.edit_block_reason(obj)
        context['initial'] = {
            'lines': budget.current_lines(obj), 'discount': format(obj.discount, '.2f'),
            'version': budget.signature(obj),
        }
        context['back_url'] = (reverse('workshop:equipment_budget', args=[link.equipment_id]) if link
                               else reverse('crud:budget_list'))
        return context
