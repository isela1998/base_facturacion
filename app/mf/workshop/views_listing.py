import logging

from django.http import JsonResponse
from django.urls import reverse_lazy
from django.views.generic import TemplateView

from mf.crud.functions import error_message, log_error
from mf.workshop import listing
from mf.workshop.mixins import WorkshopAccessMixin, WorkshopContextMixin
from mf.workshop.models import EquipmentStatus

logger = logging.getLogger(__name__)


class EquipmentListView(WorkshopAccessMixin, WorkshopContextMixin, TemplateView):
    """Listado de equipos recibidos con tarjetas de resumen y filtros."""
    template_name = 'workshop/equipment_list.html'

    def post(self, request, *args, **kwargs):
        try:
            action = request.POST['action']
            if action == 'searchdata':
                data = listing.search(request.POST)
                data['kpis'] = listing.kpis()
            else:
                data = {'error': 'Acción no válida.'}
        except Exception as e:
            log_error(logger, e, '[%s] error en acción=%s usuario=%s', __name__, request.POST.get('action'), request.user)
            data = {'error': error_message(e)}
        return JsonResponse(data, safe=False)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.base_context())
        context['title'] = 'Equipos recibidos'
        context['list_url'] = reverse_lazy('workshop:equipment_list')
        context['statuses'] = EquipmentStatus.objects.all()
        context['kpis'] = listing.kpis()
        context['max_rows'] = listing.MAX_ROWS
        return context
