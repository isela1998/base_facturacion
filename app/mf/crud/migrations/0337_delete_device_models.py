from django.db import migrations


class Migration(migrations.Migration):
    """Elimina el módulo de dispositivos (tipos, diagnósticos y observaciones).

    ATENCIÓN: al ejecutar `migrate` se BORRAN las tablas y todos sus datos.
    Hacer un respaldo de la base de datos antes.
    """

    dependencies = [
        ('crud', '0336_add_indexes'),
    ]

    operations = [
        # Orden inverso a las claves foráneas: observaciones -> diagnósticos -> tipos
        migrations.DeleteModel(
            name='DeviceComments',
        ),
        migrations.DeleteModel(
            name='DeviceDiagnostic',
        ),
        migrations.DeleteModel(
            name='DeviceType',
        ),
    ]
