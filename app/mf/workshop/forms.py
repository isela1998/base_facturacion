from django import forms
from django.db.models import Q

from mf.workshop.models import CheckItem, EquipmentStatus, EquipmentStatusTransition, EquipmentType, Technician


class CheckItemForm(forms.ModelForm):
    class Meta:
        model = CheckItem
        fields = ['description', 'kind', 'status']
        widgets = {
            'description': forms.TextInput(attrs={'placeholder': 'Ej: Memoria RAM, ¿Enciende?', 'autocomplete': 'off'}),
        }


class CheckItemChoiceField(forms.ModelMultipleChoiceField):
    def label_from_instance(self, obj):
        return '{} ({})'.format(obj.description, obj.get_kind_display())


class EquipmentTypeForm(forms.ModelForm):
    check_items = CheckItemChoiceField(
        queryset=CheckItem.objects.filter(status=True),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label='Elementos de revisión',
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Solo elementos activos, más los que este tipo ya tiene asignados (para no perderlos al guardar)
        qs = CheckItem.objects.filter(status=True)
        if self.instance and self.instance.pk:
            qs = CheckItem.objects.filter(Q(status=True) | Q(equipment_types=self.instance)).distinct()
        self.fields['check_items'].queryset = qs

    class Meta:
        model = EquipmentType
        fields = ['description', 'status', 'check_items']
        widgets = {
            'description': forms.TextInput(attrs={'placeholder': 'Ej: Laptop, Impresora', 'autocomplete': 'off'}),
        }


class TechnicianForm(forms.ModelForm):
    class Meta:
        model = Technician
        fields = ['name', 'status']
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'Nombre del técnico', 'autocomplete': 'off'}),
        }


class EquipmentStatusForm(forms.ModelForm):
    class Meta:
        model = EquipmentStatus
        fields = ['description', 'status']
        widgets = {
            'description': forms.TextInput(attrs={'autocomplete': 'off'}),
        }


class EquipmentStatusTransitionForm(forms.ModelForm):
    class Meta:
        model = EquipmentStatusTransition
        fields = ['from_status', 'to_status', 'delivery_result', 'status']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ('from_status', 'to_status'):
            qs = EquipmentStatus.objects.filter(status=True)
            if self.instance and self.instance.pk:
                qs = EquipmentStatus.objects.filter(
                    Q(status=True) | Q(pk=getattr(self.instance, name + '_id')))
            self.fields[name].queryset = qs
        self.fields['delivery_result'].required = False
        self.fields['delivery_result'].choices = [('', 'Sin resultado')] + list(
            EquipmentStatusTransition._meta.get_field('delivery_result').choices)

    def clean(self):
        cleaned = super().clean()
        origin = cleaned.get('from_status')
        target = cleaned.get('to_status')
        result = cleaned.get('delivery_result') or ''
        if origin and target:
            if origin == target:
                raise forms.ValidationError('El estado actual y el siguiente no pueden ser el mismo.')
            if origin.is_final_status:
                raise forms.ValidationError(
                    '«{}» es un estado final: un equipo en ese estado no puede pasar a otro.'.format(origin))
            if target.is_final_status and not result:
                raise forms.ValidationError(
                    'Para pasar a «{}» hay que indicar el resultado de la entrega.'.format(target))
            if not target.is_final_status and result:
                raise forms.ValidationError(
                    'El resultado de la entrega solo se indica cuando el siguiente estado es «{}».'.format(
                        EquipmentStatus.objects.filter(is_final_status=True).first() or 'Entregado'))
        return cleaned
