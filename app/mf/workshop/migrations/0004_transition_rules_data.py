from django.db import migrations

# (estado actual, estado siguiente, resultado de la entrega)
RULES = [
    ('ingresado', 'diagnosticado', ''),
    ('ingresado', 'entregado', 'NO_DIAGNOSIS'),
    ('diagnosticado', 'presupuesto_enviado', ''),
    ('presupuesto_enviado', 'en_cola', ''),
    ('presupuesto_enviado', 'listo_entrega', ''),
    ('en_cola', 'en_espera_repuesto', ''),
    ('en_cola', 'en_proceso', ''),
    ('en_espera_repuesto', 'en_proceso', ''),
    ('en_proceso', 'en_espera_repuesto', ''),
    ('en_proceso', 'listo_entrega', ''),
    ('listo_entrega', 'entregado', 'REPAIRED'),
    ('listo_entrega', 'entregado', 'BUDGET_REJECTED'),
    ('listo_entrega', 'entregado', 'NOT_REPAIRABLE'),
]


def load_rules(apps, schema_editor):
    EquipmentStatus = apps.get_model('workshop', 'EquipmentStatus')
    Rule = apps.get_model('workshop', 'EquipmentStatusTransition')
    by_code = {s.code: s for s in EquipmentStatus.objects.all()}
    for origin, target, result in RULES:
        Rule.objects.get_or_create(
            from_status=by_code[origin], to_status=by_code[target], delivery_result=result)


class Migration(migrations.Migration):

    dependencies = [
        ('workshop', '0003_equipmentstatustransition'),
    ]

    operations = [
        migrations.RunPython(load_rules, migrations.RunPython.noop),
    ]
