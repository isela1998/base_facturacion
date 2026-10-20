from django.urls import path

from mf.workshop.views_listing import EquipmentListView
from mf.workshop.views_budget import BudgetEditView, EquipmentBudgetPdfView, EquipmentBudgetView
from mf.workshop.views_delivery import DeliveryNotePdfView, DeliveryView
from mf.workshop.views_status import StatusChangeView
from mf.workshop.views_reception import EquipmentDetailView, ReceptionReceiptPdfView, ReceptionView
from mf.workshop.views import CheckItemView, EquipmentStatusView, EquipmentTypeView, TechnicianView, TransitionView

app_name = 'workshop'

urlpatterns = [
    path('equipos/', EquipmentListView.as_view(), name='equipment_list'),
    path('recepcion/', ReceptionView.as_view(), name='reception_new'),
    path('equipos/<int:pk>/', EquipmentDetailView.as_view(), name='equipment_detail'),
    path('equipos/<int:pk>/estado/', StatusChangeView.as_view(), name='status_change'),
    path('equipos/<int:pk>/presupuesto/', EquipmentBudgetView.as_view(), name='equipment_budget'),
    path('equipos/<int:pk>/presupuesto/pdf/', EquipmentBudgetPdfView.as_view(), name='equipment_budget_pdf'),
    path('presupuestos/<int:pk>/editar/', BudgetEditView.as_view(), name='budget_edit'),
    path('equipos/<int:pk>/entrega/', DeliveryView.as_view(), name='delivery'),
    path('equipos/<int:pk>/nota-entrega/', DeliveryNotePdfView.as_view(), name='delivery_note'),
    path('equipos/<int:pk>/comprobante/', ReceptionReceiptPdfView.as_view(), name='reception_receipt'),
    path('tipos-equipo/', EquipmentTypeView.as_view(), name='equipment_types'),
    path('elementos-revision/', CheckItemView.as_view(), name='check_items'),
    path('tecnicos/', TechnicianView.as_view(), name='technicians'),
    path('estados/', EquipmentStatusView.as_view(), name='statuses'),
    path('transiciones/', TransitionView.as_view(), name='transitions'),
]
