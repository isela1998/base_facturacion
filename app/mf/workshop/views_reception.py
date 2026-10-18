import logging

from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.generic import TemplateView

from mf.crud.forms import ClientForm
from mf.crud.functions import UserError, error_message, log_error
from mf.crud.models import Client
from mf.workshop import reception
from mf.workshop.mixins import WorkshopAccessMixin, WorkshopContextMixin
from mf.workshop.models import ReceivedEquipment, Technician

logger = logging.getLogger(__name__)


class ReceptionView(WorkshopAccessMixin, WorkshopContextMixin, TemplateView):
    """Registrar un equipo recibido: cliente → equipo → revisión → guardar."""
    template_name = 'workshop/reception.html'

    def post(self, request, *args, **kwargs):
        data = {}
        try:
            action = request.POST['action']
            if action == 'search_client':
                data = [reception.client_to_dict(c) for c in reception.search_clients(request.POST.get('term'))]
            elif action == 'add_client':
                data = self.add_client(request)
            elif action == 'client_equipment':
                data = reception.previous_equipment(request.POST['customer'])
            elif action == 'save':
                equipment, created = reception.create_reception(request.user, request.POST)
                data = {'id': equipment.pk, 'created': created,
                        'url': reverse('workshop:equipment_detail', args=[equipment.pk])}
            else:
                data['error'] = 'Acción no válida.'
        except Exception as e:
            log_error(logger, e, '[%s] error en acción=%s usuario=%s', __name__, request.POST.get('action'), request.user)
            data = {'error': error_message(e)}
        return JsonResponse(data, safe=False)

    @staticmethod
    def add_client(request):
        """Mismo registro de cliente que el resto del sistema: mismos campos y los mismos obligatorios."""
        form = ClientForm(request.POST)
        if not form.is_valid():
            messages = []
            for field, errors in form.errors.items():
                label = form.fields[field].label if field in form.fields else field
                messages.append('{}: {}'.format(label, ' '.join(errors)))
            raise UserError(' | '.join(messages))
        d = form.cleaned_data
        client = Client(names=d['names'], identity=d['identity'], ci=d['ci'], address=d['address'], contact=d['contact'])
        client.save()
        return reception.client_to_dict(client)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.base_context())
        context['title'] = 'Registrar equipo recibido'
        context['list_url'] = reverse_lazy('workshop:reception_new')
        context['client_form'] = ClientForm()
        context['types_config'] = reception.types_config()
        context['technicians'] = Technician.objects.filter(status=True)
        context['now_local'] = timezone.localtime().strftime('%Y-%m-%dT%H:%M')
        return context


class EquipmentDetailView(WorkshopAccessMixin, WorkshopContextMixin, TemplateView):
    """Ficha del equipo recibido con su revisión y su historial de estados."""
    template_name = 'workshop/equipment_detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        equipment = get_object_or_404(
            ReceivedEquipment.objects.select_related(
                'customer', 'equipment_type', 'technician', 'current_status', 'user'),
            pk=kwargs['pk'])
        context.update(self.base_context())
        context['title'] = 'Equipo recibido N° {}'.format(equipment.pk)
        context['list_url'] = reverse_lazy('workshop:reception_new')
        context['equipment'] = equipment
        context['components'] = [c for c in equipment.checks.all() if c.kind == 'COMPONENT']
        context['conditions'] = [c for c in equipment.checks.all() if c.kind == 'CONDITION']
        context['history'] = equipment.history.select_related('from_status', 'to_status', 'user')
        return context
