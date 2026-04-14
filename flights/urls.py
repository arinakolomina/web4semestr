# flights/urls.py
from django.urls import path
from . import views

app_name = 'flights'

urlpatterns = [
    path('', views.index, name='index'),
    path('flights/', views.flight_list, name='flight_list'),
    path('flight/<int:pk>/', views.flight_detail, name='flight_detail'),

    # URL для бронирований
    path('bookings/', views.booking_list, name='booking_list'),
    path('booking/create/', views.booking_create, name='booking_create'),
    path('booking/<int:pk>/', views.booking_detail, name='booking_detail'),
    path('booking/<int:pk>/edit/', views.booking_edit, name='booking_edit'),
    path('booking/<int:pk>/delete/', views.booking_delete, name='booking_delete'),

    # URL для услуг
    path('services/', views.service_list, name='service_list'),
    path('service/create/', views.service_create, name='service_create'),
    path('service/<int:pk>/edit/', views.service_edit, name='service_edit'),
    path('service/<int:pk>/delete/', views.service_delete, name='service_delete'),
]