from django.conf import settings
from django.db import models
from django.utils import timezone

# Elementos de revisión que se evalúan al recibir un equipo
COMPONENT = 'COMPONENT'
CONDITION = 'CONDITION'
CHECK_KIND_CHOICES = [
    (COMPONENT, 'Componente'),
    (CONDITION, 'Condición'),
]


# Resultado con el que se entrega un equipo (solo aplica al estado final «Entregado»)
RESULT_REPAIRED = 'REPAIRED'
RESULT_BUDGET_REJECTED = 'BUDGET_REJECTED'
RESULT_NOT_REPAIRABLE = 'NOT_REPAIRABLE'
RESULT_NO_DIAGNOSIS = 'NO_DIAGNOSIS'
DELIVERY_RESULT_CHOICES = [
    (RESULT_REPAIRED, 'Reparado'),
    (RESULT_BUDGET_REJECTED, 'Presupuesto no aceptado'),
    (RESULT_NOT_REPAIRABLE, 'No se pudo reparar'),
    (RESULT_NO_DIAGNOSIS, 'Retirado sin diagnóstico'),
]

# Respuesta a cada elemento de revisión al recibir un equipo
COMPONENT_GOOD = 'GOOD'
COMPONENT_DAMAGED = 'DAMAGED'
COMPONENT_NOT_CHECKED = 'NOT_CHECKED'
COMPONENT_MISSING = 'MISSING'
COMPONENT_STATE_CHOICES = [
    (COMPONENT_GOOD, 'Bueno'),
    (COMPONENT_DAMAGED, 'Dañado'),
    (COMPONENT_NOT_CHECKED, 'No revisado'),
    (COMPONENT_MISSING, 'No tiene'),
]
CONDITION_YES = 'YES'
CONDITION_NO = 'NO'
CONDITION_ANSWER_CHOICES = [
    (CONDITION_YES, 'Sí'),
    (CONDITION_NO, 'No'),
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


class EquipmentStatusTransition(models.Model):
    """Regla editable: desde qué estado se puede pasar a cuál. Cuando el destino es
    el estado final «Entregado», la regla indica con qué resultado."""
    from_status = models.ForeignKey(
        EquipmentStatus, on_delete=models.PROTECT, related_name='transitions_out', verbose_name='Estado actual')
    to_status = models.ForeignKey(
        EquipmentStatus, on_delete=models.PROTECT, related_name='transitions_in', verbose_name='Puede pasar a')
    delivery_result = models.CharField(
        max_length=20, blank=True, default='', choices=DELIVERY_RESULT_CHOICES, verbose_name='Resultado de la entrega')
    status = models.BooleanField(default=True, verbose_name='Activa')

    def __str__(self):
        result = ' ({})'.format(self.get_delivery_result_display()) if self.delivery_result else ''
        return '{} → {}{}'.format(self.from_status, self.to_status, result)

    def toJSON(self):
        return {
            'id': self.id,
            'from_status': self.from_status_id,
            'to_status': self.to_status_id,
            'from_description': self.from_status.description,
            'to_description': self.to_status.description,
            'delivery_result': self.delivery_result,
            'result_display': self.get_delivery_result_display() if self.delivery_result else '',
            'status': self.status,
        }

    class Meta:
        verbose_name = 'Regla de transición'
        verbose_name_plural = 'Reglas de transición'
        ordering = ['from_status_id', 'id']
        unique_together = [('from_status', 'to_status', 'delivery_result')]


class ReceivedEquipment(models.Model):
    """Un ingreso de equipo al taller. El número de recepción es el `id`."""
    customer = models.ForeignKey(
        'crud.Client', on_delete=models.PROTECT, related_name='received_equipment', verbose_name='Cliente')
    equipment_type = models.ForeignKey(
        EquipmentType, on_delete=models.PROTECT, related_name='received_equipment', verbose_name='Tipo de equipo')
    brand = models.CharField(max_length=100, verbose_name='Marca')
    model = models.CharField(max_length=100, verbose_name='Modelo')
    features = models.TextField(blank=True, default='', verbose_name='Características')
    entry_date = models.DateTimeField(default=timezone.now, db_index=True, verbose_name='Fecha de ingreso')
    reported_fault = models.TextField(verbose_name='Falla reportada')
    internal_notes = models.TextField(blank=True, default='', verbose_name='Observaciones internas')
    accessories = models.TextField(blank=True, default='', verbose_name='Accesorios con los que ingresa')
    technician = models.ForeignKey(
        Technician, null=True, blank=True, on_delete=models.PROTECT, related_name='received_equipment',
        verbose_name='Técnico')
    current_status = models.ForeignKey(
        EquipmentStatus, on_delete=models.PROTECT, related_name='received_equipment', verbose_name='Estado actual')
    delivery_result = models.CharField(
        max_length=20, blank=True, default='', choices=DELIVERY_RESULT_CHOICES, verbose_name='Resultado de la entrega')
    delivered_at = models.DateTimeField(null=True, blank=True, verbose_name='Fecha de entrega')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='+', verbose_name='Registrado por')
    # Evita duplicar el ingreso si el navegador reenvía la misma petición (doble clic, red lenta)
    request_token = models.CharField(max_length=36, unique=True, null=True, blank=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return 'Recepción {}'.format(self.pk)

    class Meta:
        verbose_name = 'Equipo recibido'
        verbose_name_plural = 'Equipos recibidos'
        ordering = ['-id']


class ReceivedEquipmentCheck(models.Model):
    """Respuesta a un elemento de revisión al recibir el equipo. Guarda una copia
    de la descripción para que renombrar el catálogo no altere lo ya registrado."""
    equipment = models.ForeignKey(ReceivedEquipment, on_delete=models.CASCADE, related_name='checks')
    check_item = models.ForeignKey(CheckItem, on_delete=models.PROTECT, related_name='+')
    item_description = models.CharField(max_length=80)
    kind = models.CharField(max_length=10, choices=CHECK_KIND_CHOICES)
    value = models.CharField(max_length=12)

    def display_value(self):
        choices = COMPONENT_STATE_CHOICES if self.kind == COMPONENT else CONDITION_ANSWER_CHOICES
        return dict(choices).get(self.value, self.value)

    class Meta:
        verbose_name = 'Revisión del equipo'
        verbose_name_plural = 'Revisiones del equipo'
        ordering = ['kind', 'id']
        unique_together = [('equipment', 'check_item')]


class EquipmentStatusHistory(models.Model):
    """Historial de estados de un equipo. Solo se agrega, nunca se edita ni se borra."""
    equipment = models.ForeignKey(ReceivedEquipment, on_delete=models.CASCADE, related_name='history')
    from_status = models.ForeignKey(
        EquipmentStatus, null=True, blank=True, on_delete=models.PROTECT, related_name='+')
    to_status = models.ForeignKey(EquipmentStatus, on_delete=models.PROTECT, related_name='+')
    delivery_result = models.CharField(max_length=20, blank=True, default='', choices=DELIVERY_RESULT_CHOICES)
    comments = models.TextField(blank=True, default='')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = 'Historial de estado'
        verbose_name_plural = 'Historial de estados'
        ordering = ['id']


class EquipmentBudget(models.Model):
    """Presupuesto de un equipo. Reutiliza `crud.Budget`/`DetBudget` (no se modifican);
    esta tabla solo los vincula. Un presupuesto por equipo."""
    equipment = models.OneToOneField(
        ReceivedEquipment, on_delete=models.CASCADE, related_name='budget_link', verbose_name='Equipo')
    budget = models.OneToOneField(
        'crud.Budget', on_delete=models.PROTECT, related_name='equipment_link', verbose_name='Presupuesto')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='+', verbose_name='Creado por')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return 'Presupuesto {} del equipo {}'.format(self.budget_id, self.equipment_id)

    class Meta:
        verbose_name = 'Presupuesto de equipo'
        verbose_name_plural = 'Presupuestos de equipos'


class BudgetSale(models.Model):
    """Vínculo entre un presupuesto y la venta (factura) generada a partir de él.

    Un presupuesto puede tener varias ventas a lo largo del tiempo (si se anula la factura se puede
    volver a facturar), pero solo UNA no anulada a la vez; eso se garantiza bloqueando el presupuesto
    al facturar. «Facturado» no se guarda: se calcula (venta vinculada con estado distinto de anulada)."""
    budget = models.ForeignKey('crud.Budget', on_delete=models.PROTECT, related_name='sale_links', verbose_name='Presupuesto')
    sale = models.OneToOneField('crud.Sale', on_delete=models.PROTECT, related_name='budget_link', verbose_name='Venta')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='+', verbose_name='Facturado por')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return 'Presupuesto {} → venta {}'.format(self.budget_id, self.sale_id)

    class Meta:
        verbose_name = 'Factura de presupuesto'
        verbose_name_plural = 'Facturas de presupuestos'


class WorkshopCredit(models.Model):
    """Marca una deuda (`crud.Credit`) como del taller. Un cliente puede tener una deuda general y,
    aparte, una del taller: así los abonos quedan atribuidos a una u otra y los reportes salen exactos.
    Las deudas que no están aquí son generales (todas las anteriores al módulo de taller)."""
    credit = models.OneToOneField('crud.Credit', on_delete=models.PROTECT, related_name='workshop_credit', verbose_name='Deuda')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return 'Deuda del taller {}'.format(self.credit_id)

    class Meta:
        verbose_name = 'Deuda del taller'
        verbose_name_plural = 'Deudas del taller'
