import json
import logging

from django.contrib import messages
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404
from django.template.loader import get_template
from django.urls import reverse, reverse_lazy
from django.views.generic import TemplateView, View
from xhtml2pdf import pisa

from mf.crud.functions import UserError, error_message, getCompanyData, log_error
from mf.workshop import budget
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
