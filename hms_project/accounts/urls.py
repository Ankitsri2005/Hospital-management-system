from django.urls import path
from . import views

urlpatterns = [
    path('signup/', views.signup_choose, name='signup_choose'),
    path('signup/doctor/', views.doctor_signup, name='doctor_signup'),
    path('signup/patient/', views.patient_signup, name='patient_signup'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('google/connect/', views.google_auth_init, name='google_auth_init'),
    path('google/callback/', views.google_auth_callback, name='google_auth_callback'),
]
