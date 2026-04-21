# flights/admin.py
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from django.urls import reverse
from .models import User, Airport, Flight, Service, Booking, BookingService


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'bonus_card_number', 'is_active', 'date_joined')
    list_filter = ('is_active', 'is_staff', 'date_joined')
    search_fields = ('username', 'email')
    date_hierarchy = 'date_joined'

    fieldsets = UserAdmin.fieldsets + (
        ('Бонусная программа', {'fields': ('bonus_card_number',)}),
    )


@admin.register(Airport)
class AirportAdmin(admin.ModelAdmin):
    list_display = ('code', 'city')
    list_display_links = ('code', 'city')
    search_fields = ('code', 'city')
    list_filter = ('city',)


@admin.register(Flight)
class FlightAdmin(admin.ModelAdmin):
    list_display = ('flight_number', 'route', 'departure_time', 'price', 'status_colored')
    list_filter = ('status', 'origin', 'departure_time')
    date_hierarchy = 'departure_time'
    search_fields = ('flight_number', 'origin__city', 'destination__city')
    list_display_links = ('flight_number', 'route')
    raw_id_fields = ('origin', 'destination')

    @admin.display(description="Маршрут")
    def route(self, obj):
        return f"{obj.origin.city} → {obj.destination.city}"

    @admin.display(description="Статус")
    def status_colored(self, obj):
        colors = {
            'SCH': ('green', 'По расписанию'),
            'DEL': ('orange', 'Задержан'),
            'DEP': ('blue', 'Вылетел'),
            'CAN': ('red', 'Отменён'),
        }
        color, label = colors.get(obj.status, ('gray', obj.get_status_display()))
        return format_html('<span style="color: {}; font-weight: bold;">{}</span>', color, label)


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'description_preview')
    search_fields = ('name', 'description')

    @admin.display(description="Описание")
    def description_preview(self, obj):
        if obj.description:
            return obj.description[:50] + ('...' if len(obj.description) > 50 else '')
        return "-"


class BookingServiceInline(admin.TabularInline):
    model = BookingService
    extra = 0
    fields = ('service', 'quantity')


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'flight', 'is_paid', 'created_at')
    list_filter = ('is_paid', 'created_at', 'flight')
    date_hierarchy = 'created_at'
    search_fields = ('user__username', 'flight__flight_number')
    list_display_links = ('id', 'user')
    raw_id_fields = ('user', 'flight')
    inlines = [BookingServiceInline]


@admin.register(BookingService)
class BookingServiceAdmin(admin.ModelAdmin):
    list_display = ('id', 'booking', 'service', 'quantity')
    list_filter = ('service',)
    raw_id_fields = ('booking', 'service')