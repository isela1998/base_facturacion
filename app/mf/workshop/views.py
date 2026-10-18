import logging

from django.db import transaction
from django.http import JsonResponse
from django.urls import reverse_lazy
from django.views.generic import TemplateView

from mf.crud.functions import UserError, error_message, log_error
from mf.workshop.forms import (
    CheckItemForm, EquipmentStatusForm, EquipmentStatusTransitionForm, EquipmentTypeForm, TechnicianForm)
from mf.workshop.mixins import WorkshopAccessMixin, WorkshopContextMixin
from mf.workshop.models import CheckItem, EquipmentStatus, EquipmentStatusTransition, EquipmentType, Technician

logger = logging.getLogger(__name__)


class CatalogView(WorkshopAccessMixin, WorkshopContextMixin, TemplateView):
    """Pantalla genérica de catálogo: lista + alta + edición + activar/desactivar.

    Los catálogos no se borran: se desactivan, para no romper los registros que
    ya los usan. Cada catálogo concreto solo define modelo, formulario y columnas.
    """
    template_name = 'workshop/catalog_list.html'
    model = None
    form_class = None
    title = ''
    noun = ''
    url_name = ''
    help_text = ''
    allow_add = True
    new_label = None  # texto del botón y del modal; por defecto «Nuevo <noun>»
    # [{'key': ..., 'label': ..., 'type': 'text' | 'bool' | 'list'}]
    columns = []

    def get_queryset(self):
        return self.model.objects.all()

    def post(self, request, *args, **kwargs):
        data = {}
        try:
            action = request.POST['action']
            if action == 'searchdata':
                data = [i.toJSON() for i in self.get_queryset()]
            elif action == 'add':
                if not self.allow_add:
                    raise UserError('En este catálogo no se pueden agregar registros.')
                self.save_form(None)
            elif action == 'edit':
                self.save_form(request.POST['id'])
            elif action == 'toggle':
                with transaction.atomic():
                    obj = self.model.objects.select_for_update().get(pk=request.POST['id'])
                    obj.status = not obj.status
                    obj.save(update_fields=['status'])
            else:
                data['error'] = 'Acción no válida.'
        except Exception as e:
            log_error(logger, e, '[%s] error en acción=%s usuario=%s', __name__, request.POST.get('action'), request.user)
            data['error'] = error_message(e)
        return JsonResponse(data, safe=False)

    def save_form(self, pk):
        with transaction.atomic():
            instance = self.model.objects.select_for_update().get(pk=pk) if pk else None
            form = self.form_class(self.request.POST, instance=instance)
            if not form.is_valid():
                messages = []
                for field, errors in form.errors.items():
                    label = form.fields[field].label if field in form.fields else field
                    messages.append('{}: {}'.format(label, ' '.join(errors)))
                raise UserError(' | '.join(messages))
            form.save()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.base_context())
        context['title'] = self.title
        context['noun'] = self.noun
        context['help_text'] = self.help_text
        context['allow_add'] = self.allow_add
        context['new_label'] = self.new_label or 'Nuevo {}'.format(self.noun)
        context['list_url'] = reverse_lazy(self.url_name)
        context['form'] = self.form_class()
        context['columns'] = self.columns
        context['catalog_config'] = {
            'noun': self.noun,
            'new_label': self.new_label or 'Nuevo {}'.format(self.noun),
            'allow_add': self.allow_add,
            'columns': self.columns,
        }
        return context


class EquipmentTypeView(CatalogView):
    model = EquipmentType
    form_class = EquipmentTypeForm
    title = 'Tipos de equipo'
    noun = 'tipo de equipo'
    url_name = 'workshop:equipment_types'
    help_text = 'Marca los elementos que se revisan al recibir este tipo de equipo.'
    columns = [
        {'key': 'description', 'label': 'Tipo de equipo', 'type': 'text'},
        {'key': 'check_items_text', 'label': 'Elementos de revisión', 'type': 'list'},
        {'key': 'status', 'label': 'Activo', 'type': 'bool'},
    ]

    def get_queryset(self):
        return EquipmentType.objects.prefetch_related('check_items')


class CheckItemView(CatalogView):
    model = CheckItem
    form_class = CheckItemForm
    title = 'Elementos de revisión'
    noun = 'elemento de revisión'
    url_name = 'workshop:check_items'
    help_text = 'Componente: se registra su estado (Bueno, Dañado, No revisado, No tiene). Condición: se responde Sí o No.'
    columns = [
        {'key': 'description', 'label': 'Elemento', 'type': 'text'},
        {'key': 'kind_display', 'label': 'Tipo', 'type': 'text'},
        {'key': 'status', 'label': 'Activo', 'type': 'bool'},
    ]


class TechnicianView(CatalogView):
    model = Technician
    form_class = TechnicianForm
    title = 'Técnicos'
    noun = 'técnico'
    url_name = 'workshop:technicians'
    columns = [
        {'key': 'name', 'label': 'Técnico', 'type': 'text'},
        {'key': 'status', 'label': 'Activo', 'type': 'bool'},
    ]


class EquipmentStatusView(CatalogView):
    model = EquipmentStatus
    form_class = EquipmentStatusForm
    title = 'Estados de equipo'
    noun = 'estado'
    url_name = 'workshop:statuses'
    allow_add = False
    help_text = 'Los estados son fijos: solo se puede cambiar su nombre o desactivarlos.'
    columns = [
        {'key': 'description', 'label': 'Estado', 'type': 'text'},
        {'key': 'is_final_status', 'label': 'Estado final', 'type': 'bool'},
        {'key': 'status', 'label': 'Activo', 'type': 'bool'},
    ]


class TransitionView(CatalogView):
    model = EquipmentStatusTransition
    form_class = EquipmentStatusTransitionForm
    title = 'Reglas de transición de estados'
    noun = 'regla'
    new_label = 'Nueva regla'
    url_name = 'workshop:transitions'
    help_text = ('Define a qué estado puede pasar un equipo desde cada estado. '
                 'Al pasar a «Entregado al cliente» hay que indicar el resultado de la entrega.')
    columns = [
        {'key': 'from_description', 'label': 'Estado actual', 'type': 'text'},
        {'key': 'to_description', 'label': 'Puede pasar a', 'type': 'text'},
        {'key': 'result_display', 'label': 'Resultado de la entrega', 'type': 'text'},
        {'key': 'status', 'label': 'Activa', 'type': 'bool'},
    ]

    def get_queryset(self):
        return EquipmentStatusTransition.objects.select_related('from_status', 'to_status')
