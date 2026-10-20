import logging

from django.contrib import messages
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404
from django.template.loader import get_template
from django.urls import reverse
from django.views.generic import View
from xhtml2pdf import pisa

from mf.crud.functions import UserError, error_message, getCompanyData, log_error
from mf.workshop import delivery, invoicing
from mf.workshop.mixins import WorkshopAccessMixin
from mf.workshop.models import EquipmentBudget, EquipmentStatusHistory, ReceivedEquipment
from mf.workshop.views_reception import ReceptionReceiptPdfView

logger = logging.getLogger(__name__)


class DeliveryView(WorkshopAccessMixin, View):
    """Opciones de entrega de un equipo y registro de la entrega elegida."""

    def post(self, request, pk):
        try:
            action = request.POST['action']
            if action == 'options':
                equipment = ReceivedEquipment.objects.select_related(
                    'customer', 'equipment_type', 'current_status').filter(pk=pk).first()
                if equipment is None:
                    raise UserError('El equipo no existe.')
                data = {
                    'equipment': {
                        'id': equipment.pk, 'customer': equipment.customer.names,
                        'description': '{} · {} {}'.format(equipment.equipment_type, equipment.brand, equipment.model),
                        'status_id': equipment.current_status_id, 'status': equipment.current_status.description,
                        'is_final': equipment.current_status.is_final_status,
                        'accessories': equipment.accessories,
                    },
                    'options': [] if equipment.current_status.is_final_status else delivery.options(equipment),
                }
            elif action == 'deliver':
                done = delivery.deliver(request.user, pk, request.POST)
                data = {'status': done.current_status.description, 'note_url': reverse('workshop:delivery_note', args=[done.pk])}
            else:
                data = {'error': 'Ha ocurrido un error'}
        except Exception as e:
            log_error(logger, e, '[%s] error en acción=%s equipo=%s usuario=%s',
                      __name__, request.POST.get('action'), pk, request.user)
            data = {'error': error_message(e)}
        return JsonResponse(data)


class DeliveryNotePdfView(ReceptionReceiptPdfView):
    """Nota de entrega en PDF (solo equipos ya entregados). Número = id del ingreso."""

    def get(self, request, pk):
        equipment = get_object_or_404(
            ReceivedEquipment.objects.select_related('customer', 'equipment_type', 'current_status', 'user'), pk=pk)
        if not (equipment.current_status.is_final_status and equipment.delivered_at):
            messages.error(request, 'La nota de entrega solo existe para equipos ya entregados.')
            return HttpResponseRedirect(reverse('workshop:equipment_detail', args=[pk]))
        try:
            entry = (EquipmentStatusHistory.objects.select_related('user')
                     .filter(equipment=equipment, to_status__is_final_status=True).order_by('-id').first())
            link = EquipmentBudget.objects.select_related('budget').filter(equipment=equipment).first()
            sale_link = invoicing.active_link(link.budget) if link else None
            html = get_template('workshop/delivery_note.html').render({
                'equipment': equipment, 'entry': entry, 'budget': link.budget if link else None,
                'sale': sale_link.sale if sale_link else None,
                'comp': getCompanyData(), 'icon': self.logo_uri(),
            })
            response = HttpResponse(content_type='application/pdf')
            status = pisa.CreatePDF(html, dest=response, link_callback=self.link_callback)
            if status.err:
                raise RuntimeError('xhtml2pdf devolvió {} error(es)'.format(status.err))
            return response
        except Exception as e:
            log_error(logger, e, '[%s] error generando nota de entrega equipo=%s usuario=%s', __name__, pk, request.user)
            messages.error(request, 'No se pudo generar la nota de entrega. Intenta de nuevo o avisa al administrador.')
        return HttpResponseRedirect(reverse('workshop:equipment_detail', args=[pk]))
