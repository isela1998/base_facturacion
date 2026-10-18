from datetime import date

from django.contrib.auth.mixins import LoginRequiredMixin

from mf.crud.functions import get_dollar, getCompanyData, get_events_today, get_q_events_today


class WorkshopAccessMixin(LoginRequiredMixin):
    """Acceso al módulo del taller.

    Decisión del negocio: por ahora cualquier usuario con sesión tiene acceso
    completo al módulo. Si más adelante se quiere restringir por permisos, este
    es el único sitio que hay que cambiar (todas las vistas del taller lo usan).
    """


class WorkshopContextMixin:
    """Datos que necesitan las plantillas base (menú, cabecera)."""

    def base_context(self):
        return {
            'data': getCompanyData(),
            'dl': get_dollar(),
            'today': date.today(),
            'events': get_events_today(),
            'q_events': get_q_events_today(),
        }
