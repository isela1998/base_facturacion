import logging

from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.generic import View

from mf.crud.functions import error_message, log_error
from mf.workshop import status_change
from mf.workshop.mixins import WorkshopAccessMixin
from mf.workshop.models import ReceivedEquipment, Technician

logger = logging.getLogger(__name__)


class StatusChangeView(WorkshopAccessMixin, View):
    """Opciones de cambio de estado de un equipo y aplicación del cambio elegido."""

    def post(self, request, pk):
        equipment = get_object_or_404(
            ReceivedEquipment.objects.select_related('customer', 'equipment_type', 'current_status', 'technician'), pk=pk)
        try:
            action = request.POST['action']
            if action == 'options':
                options = status_change.available_options(equipment)
                data = {
                    'equipment': {
                        'id': equipment.pk,
                        'customer': equipment.customer.names,
                        'description': '{} · {} {}'.format(equipment.equipment_type, equipment.brand, equipment.model),
                        'status_id': equipment.current_status_id,
                        'status': equipment.current_status.description,
                        'status_code': equipment.current_status.code,
                        'is_final': equipment.current_status.is_final_status,
                        'technician': equipment.technician_id or '',
                    },
                    'options': [{'to_status': o.to_status_id, 'description': o.to_status.description} for o in options],
                    'technicians': [{'id': t.id, 'name': t.name} for t in Technician.objects.filter(status=True)],
                }
            elif action == 'change':
                updated = status_change.change_status(request.user, pk, request.POST)
                data = {'ok': True, 'status': updated.current_status.description, 'status_code': updated.current_status.code}
            else:
                data = {'error': 'Acción no válida.'}
        except Exception as e:
            log_error(logger, e, '[%s] error en acción=%s equipo=%s usuario=%s', __name__, request.POST.get('action'), pk, request.user)
            data = {'error': error_message(e)}
        return JsonResponse(data)
