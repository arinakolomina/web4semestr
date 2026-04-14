# flights/admin.py
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Airport, Flight, Booking

admin.site.register(User, UserAdmin)

@admin.register(Airport)
class AirportAdmin(admin.ModelAdmin):
    list_display = ('code', 'city')
    search_fields = ('code', 'city')

@admin.register(Flight)
class FlightAdmin(admin.ModelAdmin):
    list_display = ('flight_number', 'origin', 'destination', 'departure_time', 'price', 'status')
    list_filter = ('status', 'origin', 'destination')
    search_fields = ('flight_number',)

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('user', 'flight', 'is_paid', 'created_at')
    list_filter = ('is_paid',)

from .models import Service, BookingService

@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ('name', 'price')
    search_fields = ('name',)

@admin.register(BookingService)
class BookingServiceAdmin(admin.ModelAdmin):
    list_display = ('booking', 'service', 'quantity', 'added_at')
    list_filter = ('service', 'added_at')