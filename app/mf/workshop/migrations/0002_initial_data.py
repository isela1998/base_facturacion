from django.db import migrations

# (code, descripción, es estado final) — el orden define el orden de la lista
STATUSES = [
    ('ingresado', 'Ingresado', False),
    ('diagnosticado', 'Diagnosticado', False),
    ('presupuesto_enviado', 'Presupuesto enviado al cliente', False),
    ('en_cola', 'En cola de reparación', False),
    ('en_proceso', 'En proceso de reparación', False),
    ('en_espera_repuesto', 'En espera de repuesto', False),
    ('listo_entrega', 'Listo para entregar', False),
    ('entregado', 'Entregado al cliente', True),
]

COMPONENT = 'COMPONENT'
CONDITION = 'CONDITION'

CHECK_ITEMS = [
    ('Memoria RAM', COMPONENT),
    ('Disco duro', COMPONENT),
    ('Fuente de poder', COMPONENT),
    ('Placa', COMPONENT),
    ('¿Enciende?', CONDITION),
    ('¿Da video?', CONDITION),
    ('¿Inicia el sistema operativo?', CONDITION),
    ('¿Imprime?', CONDITION),
]

PC_ITEMS = ['Memoria RAM', 'Disco duro', 'Fuente de poder', 'Placa',
            '¿Enciende?', '¿Da video?', '¿Inicia el sistema operativo?']

EQUIPMENT_TYPES = [
    ('Computadora de mesa', PC_ITEMS),
    ('Laptop', PC_ITEMS),
    ('Impresora', ['Fuente de poder', 'Placa', '¿Enciende?', '¿Imprime?']),
    ('Otro', ['¿Enciende?']),
]


def load_initial_data(apps, schema_editor):
    EquipmentStatus = apps.get_model('workshop', 'EquipmentStatus')
    CheckItem = apps.get_model('workshop', 'CheckItem')
    EquipmentType = apps.get_model('workshop', 'EquipmentType')

    for code, description, is_final in STATUSES:
        EquipmentStatus.objects.get_or_create(
            code=code, defaults={'description': description, 'is_final_status': is_final})

    items = {}
    for description, kind in CHECK_ITEMS:
        items[description], _ = CheckItem.objects.get_or_create(description=description, kind=kind)

    for description, item_names in EQUIPMENT_TYPES:
        equipment_type, created = EquipmentType.objects.get_or_create(description=description)
        if created:
            equipment_type.check_items.set([items[n] for n in item_names])


class Migration(migrations.Migration):

    dependencies = [
        ('workshop', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(load_initial_data, migrations.RunPython.noop),
    ]
