from django.http import JsonResponse, HttpResponse, HttpResponseRedirect, HttpRequest
from django.views.generic import ListView, CreateView, TemplateView, UpdateView, DeleteView, View
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.urls import reverse_lazy
from django.db import transaction
from datetime import date, datetime, timedelta
import json
from django.utils import timezone


from mf.crud.mixins import IsSuperuserMixin, ValidatePermissionMixin
from django.contrib.auth.mixins import LoginRequiredMixin

from mf.crud.models import DeviceDiagnostic, DeviceComments, Client
from mf.crud.forms import DeviceDiagnosticForm, ClientForm, DeviceCommentsForm
from mf.crud.functions import *
from django.db.models import Q

import os
from django.conf import settings
from django.template.loader import get_template
from xhtml2pdf import pisa
# from django_xhtml2pdf.utils import pdf_decorator
from django.contrib.staticfiles import finders

class DeviceDiagnosticListView(LoginRequiredMixin, ListView):
    model = DeviceDiagnostic
    template_name = 'deviceDiagnostic/list.html'
    permission_required = 'view_devicediagnostic'

    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        data = {}
        db = 'default'
        try:
            sede = 'default'
            action = request.POST['action']
            if action == 'searchdata':
                data = []
                all = int(request.POST['all'])
                start = request.POST['start']
                end = request.POST['end']
                if all == 1:
                    for i in DeviceDiagnostic.objects.all():
                        item = i.toJSON()
                        data.append(item)
                else:
                    for i in DeviceDiagnostic.objects.filter(datejoined__gte=start, datejoined__lte=end):
                        item = i.toJSON()
                        data.append(item)  
            elif action == 'searchdata2':
                data = []
                for i in DeviceComments.objects.filter(deviceDiagnostic__id=request.POST['id']).exclude(status=0):
                    item = i.toJSON()
                    data.append(item)                 
            elif action == 'add':
                try:
                    diagnostic = DeviceDiagnostic()
                    diagnostic.client_id = request.POST['client']
                    diagnostic.device_id = request.POST['device']
                    diagnostic.brand = request.POST['brand']
                    diagnostic.model = request.POST['model']
                    diagnostic.comments = request.POST['comments']
                    diagnostic.turn_on = request.POST['turn_on']
                    diagnostic.working_os = request.POST['working_os']
                    diagnostic.display = request.POST['display']
                    diagnostic.ram = request.POST['ram']
                    diagnostic.disk = request.POST['disk']
                    diagnostic.power_supply = request.POST['power_supply']
                    diagnostic.charger = request.POST['charger']
                    diagnostic.observation = request.POST['observation']
                    diagnostic.status = request.POST['status']
                    diagnostic.save()
                except Exception as e:
                    data['error'] = str(e)

            elif action == 'comment':
                now = timezone.localtime(timezone.now())
                datejoined = date.today().strftime('%Y-%m-%d')
                dateHour = now
                device_id = request.POST['idDevice']

                with transaction.atomic():
                    c = DeviceComments()
                    c.deviceDiagnostic_id = device_id
                    c.datejoined = datejoined
                    c.datehour = dateHour.strftime('%Y-%m-%d %I:%M %p')
                    c.observation = request.POST['observation']
                    c.save()

                    d = DeviceDiagnostic.objects.get(pk=device_id)
                    d.status = request.POST['status']
                    d.save()
            elif action == 'search_client':
                data = []
                term = request.POST['term']
                client = Client.objects.using(db).filter(names__icontains=term)[0:10]
                ci = Client.objects.using(db).filter(ci__icontains=term)[0:10]
                for i in client:
                    exist = 0
                    item = i.toJSON()
                    item['text'] = i.names + ' ' + i.identity + '-' + i.ci
                    for d in data:
                        if d['id'] == i.id:
                            exist = 1
                    if exist == 0:
                        data.append(item)
                for i in ci:
                    exist = 0
                    item = i.toJSON()
                    item['text'] = i.names + ' ' + i.identity + '-' + i.ci
                    for d in data:
                        if d['id'] == i.id:
                            exist = 1
                    if exist == 0:
                        data.append(item)
            elif action == 'addClient':
                cli = Client()
                cli.names = request.POST['names']
                cli.identity = request.POST['identity']
                cli.ci = request.POST['ci']
                cli.address = request.POST['address']
                cli.contact = request.POST['contact']
                cli.save(using='default')
                data = {
                    'id': cli.pk,
                    'names': cli.names,
                    'ci': cli.identity + '-' + cli.ci
                }
            elif action == 'deleteItem':
                group = request.user.groups.first()
                if group.id != 1:
                    data['error'] = 'Disculpe, usted no tiene permisos para ejecutar esta acción'
                else:
                    with transaction.atomic():
                        d = DeviceComments.objects.get(pk=request.POST['id'])
                        d.status = 0
                        d.save()
            else:
                data['error'] = 'Ha ocurrido un error'
        except Exception as e:
            data['error'] = str(e)
        return JsonResponse(data, safe=False)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Listado de Diagnósticos'
        context['dl'] = get_dollar()
        context['month'] = date.today().month
        context['monthName'] = getMonthName(int(date.today().month))
        context['year'] = date.today().year
        context['form'] = DeviceDiagnosticForm()
        context['formComments'] = DeviceCommentsForm()
        context['formClient'] = ClientForm()
        context['data'] = getCompanyData()
        context['today'] = date.today()
        context['events'] = get_events_today()
        context['q_events'] = get_q_events_today()
        context['cli'] = []
        return context

class ReceiptPdfView(LoginRequiredMixin, ValidatePermissionMixin, TemplateView):
    permission_required = 'view_product'

    def link_callback(self, uri, rel):
            """
            Convert HTML URIs to absolute system paths so xhtml2pdf can access those
            resources
            """
            result = finders.find(uri)
            if result:
                    if not isinstance(result, (list, tuple)):
                            result = [result]
                    result = list(os.path.realpath(path) for path in result)
                    path=result[0]
            else:
                    sUrl = settings.STATIC_URL        # Typically /static/
                    sRoot = settings.STATIC_ROOT      # Typically /home/userX/project_static/
                    mUrl = settings.MEDIA_URL         # Typically /media/
                    mRoot = settings.MEDIA_ROOT       # Typically /home/userX/project_static/media/

                    if uri.startswith(mUrl):
                            path = os.path.join(mRoot, uri.replace(mUrl, ""))
                    elif uri.startswith(sUrl):
                            path = os.path.join(sRoot, uri.replace(sUrl, ""))
                    else:
                            return uri

            # make sure that file exists
            if not os.path.isfile(path):
                    raise Exception(
                            'media URI must start with %s or %s' % (sUrl, mUrl)
                    )
            return path

    def get(self, request, *args, **kwargs):
        data = []
        try:
            template = get_template('deviceDiagnostic/receipt.html')
            direction = []

            dataCompany = getCompanyData()
            receipt= DeviceDiagnostic.objects.filter(pk=self.kwargs['s'])
            for i in receipt:
                item = i.toJSON()
                data.append(item)
            print(data)
            server_url = request.build_absolute_uri('/')
            context = {
                'data': data, 
                #'today': today,
                'comp': dataCompany,
                'url': getStaticUrl(),
                'icon': server_url + 'media/img/logo/logo.png',
            }
            html = template.render(context)
            response = HttpResponse(content_type='application/pdf')
            pisa_status = pisa.CreatePDF(
                html, dest=response,
                link_callback=self.link_callback    
            )
            return response
        except:
            pass
        return HttpResponseRedirect(reverse_lazy('crud:diagnostic_list'))