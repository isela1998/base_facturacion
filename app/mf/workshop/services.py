from mf.workshop.models import EquipmentStatusTransition


def allowed_transitions(status):
    """Reglas vigentes desde `status`: activas y con ambos estados activos.

    Cada elemento tiene `to_status` y `delivery_result` (vacío salvo que el destino
    sea el estado final). Es la única fuente de verdad de qué cambios de estado se
    pueden ofrecer y aceptar: la pantalla y el servidor deben usarla las dos.
    """
    return list(
        EquipmentStatusTransition.objects
        .filter(from_status=status, status=True, from_status__status=True, to_status__status=True)
        .select_related('to_status')
        .order_by('to_status_id', 'id')
    )
