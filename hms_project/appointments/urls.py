from django.urls import path
from . import views

urlpatterns = [
    path('', views.patient_dashboard, name='home'),
    path('doctor/dashboard/', views.doctor_dashboard, name='doctor_dashboard'),
    path('doctor/availability/add/', views.add_availability, name='add_availability'),
    path('doctor/availability/delete/<int:slot_id>/', views.delete_availability, name='delete_availability'),
    path('patient/dashboard/', views.patient_dashboard, name='patient_dashboard'),
    path('patient/doctors/<int:doctor_id>/slots/', views.doctor_slots, name='doctor_slots'),
    path('patient/book/<int:slot_id>/', views.book_appointment, name='book_appointment'),
]
