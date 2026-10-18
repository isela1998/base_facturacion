from django.db import models

# Elementos de revisión que se evalúan al recibir un equipo
COMPONENT = 'COMPONENT'
CONDITION = 'CONDITION'
CHECK_KIND_CHOICES = [
    (COMPONENT, 'Componente'),
    (CONDITION, 'Condición'),
]


class CheckItem(models.Model):
    """Elemento que se revisa al recibir un equipo: un componente (RAM, disco...)
    o una condición de ingreso (¿enciende?, ¿da video?...)."""
    description = models.CharField(max_length=80, verbose_name='Descripción')
    kind = models.CharField(max_length=10, choices=CHECK_KIND_CHOICES, verbose_name='Tipo de elemento')
    status = models.BooleanField(default=True, verbose_name='Activo')

    def __str__(self):
        return self.description

    def toJSON(self):
        return {
            'id': self.id,
            'description': self.description,
            'kind': self.kind,
            'kind_display': self.get_kind_display(),
            'status': self.status,
        }

    class Meta:
        verbose_name = 'Elemento de revisión'
        verbose_name_plural = 'Elementos de revisión'
        ordering = ['kind', 'id']
        unique_together = [('description', 'kind')]


class EquipmentType(models.Model):
    """Tipo de equipo que recibe el taller (laptop, impresora...). Define qué
    elementos de revisión se piden al recibirlo."""
    description = models.CharField(max_length=50, unique=True, verbose_name='Descripción')
    status = models.BooleanField(default=True, verbose_name='Activo')
    check_items = models.ManyToManyField(
        CheckItem, blank=True, related_name='equipment_types', verbose_name='Elementos de revisión')

    def __str__(self):
        return self.description

    def toJSON(self):
        items = list(self.check_items.all())
        return {
            'id': self.id,
            'description': self.description,
            'status': self.status,
            'check_items': [i.id for i in items],
            'check_items_text': [i.description for i in items],
        }

    class Meta:
        verbose_name = 'Tipo de equipo'
        verbose_name_plural = 'Tipos de equipo'
        ordering = ['id']


class EquipmentStatus(models.Model):
    """Estado por el que pasa un equipo dentro del taller. El `code` es fijo (la
    lógica del módulo se apoya en él); la descripción se puede editar."""
    code = models.CharField(max_length=30, unique=True, editable=False, verbose_name='Código')
    description = models.CharField(max_length=80, unique=True, verbose_name='Descripción')
    status = models.BooleanField(default=True, verbose_name='Activo')
    is_final_status = models.BooleanField(default=False, editable=False, verbose_name='Estado final')

    def __str__(self):
        return self.description

    def toJSON(self):
        return {
            'id': self.id,
            'code': self.code,
            'description': self.description,
            'status': self.status,
            'is_final_status': self.is_final_status,
        }

    class Meta:
        verbose_name = 'Estado de equipo'
        verbose_name_plural = 'Estados de equipo'
        ordering = ['id']


class Technician(models.Model):
    name = models.CharField(max_length=150, unique=True, verbose_name='Nombre')
    status = models.BooleanField(default=True, verbose_name='Activo')

    def __str__(self):
        return self.name

    def toJSON(self):
        return {'id': self.id, 'name': self.name, 'status': self.status}

    class Meta:
        verbose_name = 'Técnico'
        verbose_name_plural = 'Técnicos'
        ordering = ['name']
