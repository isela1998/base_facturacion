from django.urls import path

from mf.workshop.views import CheckItemView, EquipmentStatusView, EquipmentTypeView, TechnicianView, TransitionView

app_name = 'workshop'

urlpatterns = [
    path('tipos-equipo/', EquipmentTypeView.as_view(), name='equipment_types'),
    path('elementos-revision/', CheckItemView.as_view(), name='check_items'),
    path('tecnicos/', TechnicianView.as_view(), name='technicians'),
    path('estados/', EquipmentStatusView.as_view(), name='statuses'),
    path('transiciones/', TransitionView.as_view(), name='transitions'),
]
