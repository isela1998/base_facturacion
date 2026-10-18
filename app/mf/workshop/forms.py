from django import forms
from django.db.models import Q

from mf.workshop.models import CheckItem, EquipmentStatus, EquipmentType, Technician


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
