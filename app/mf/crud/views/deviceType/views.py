from django.http import JsonResponse
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.views.generic import TemplateView

from django.contrib.auth.mixins import LoginRequiredMixin
from mf.crud.mixins import IsSuperuserMixin, ValidatePermissionMixin

from mf.crud.models import DeviceType
from mf.crud.forms import DeviceTypeForm
from mf.crud.functions import *

class DeviceTypeListView(LoginRequiredMixin, ValidatePermissionMixin, TemplateView):
    template_name = 'deviceType/list.html'
    permission_required = 'view_devicetype'

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        data = {}
        db = 'default'
        try:
            action = request.POST['action']
            if action == 'searchdata':
                data = []
                for i in DeviceType.objects.using(db).all():
                    data.append(i.toJSON())
            elif action == 'add':
                device = DeviceType()
                device.name = request.POST['name']
                device.save(using='default')
            elif action == 'edit':
                device = DeviceType.objects.using(db).get(pk=request.POST['id'])
                device.name = request.POST['name']
                device.status = request.POST['status']
                device.save(using='default')
            elif action == 'delete':
                device = DeviceType.objects.using(db).get(pk=request.POST['id'])
                device.status = 0
                device.save(using='default')
            else:
                data['error'] = 'Ha ocurrido un error'
        except Exception as e:
            data['error'] = str(e)
        return JsonResponse(data, safe=False)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Tipos de dispositivos'
        context['list_url'] = reverse_lazy('crud:device_list')
        context['dl'] = get_dollar()
        context['form'] = DeviceTypeForm()
        context['data'] = getCompanyData()
        context['today'] = date.today()
        context['events'] = get_events_today()
        context['q_events'] = get_q_events_today()
        return context

