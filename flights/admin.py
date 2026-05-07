# flights/admin.py
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from django.urls import reverse
from django.http import HttpResponse
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from io import BytesIO
from django.conf import settings
import os
from simple_history.admin import SimpleHistoryAdmin
from import_export.admin import ImportExportModelAdmin
from import_export import resources
from .models import User, Airport, Flight, Service, Booking, BookingService, LoyaltyLevel

admin.site.enable_nav_sidebar = True
admin.site.enable_theme_toggle = False

admin.site.site_header = "Администрирование SkyFinder"
admin.site.site_title = "SkyFinder Admin"
admin.site.index_title = "Панель управления SkyFinder"


# ============================================================
# РЕСУРСЫ ДЛЯ ЭКСПОРТА В EXCEL
# ============================================================
class FlightResource(resources.ModelResource):
    class Meta:
        model = Flight
        fields = ('flight_number', 'origin__city', 'destination__city', 'departure_time', 'price', 'status')
        export_order = ('flight_number', 'origin__city', 'destination__city', 'departure_time', 'price', 'status')

    def dehydrate_origin__city(self, flight):
        return flight.origin.city

    def dehydrate_destination__city(self, flight):
        return flight.destination.city


class BookingResource(resources.ModelResource):
    class Meta:
        model = Booking
        fields = ('id', 'user__username', 'flight__flight_number', 'is_paid', 'created_at')
        export_order = ('id', 'user__username', 'flight__flight_number', 'is_paid', 'created_at')

    def dehydrate_user__username(self, booking):
        return booking.user.username

    def dehydrate_flight__flight_number(self, booking):
        return booking.flight.flight_number


# ============================================================
# ДЕЙСТВИЕ: ГЕНЕРАЦИЯ PDF С БИЛЕТОМ
# ============================================================
def generate_ticket_pdf(modeladmin, request, queryset):
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    font_paths = [
        os.path.join(settings.BASE_DIR, 'DejaVuSans.ttf'),
        os.path.join(settings.BASE_DIR, 'arial.ttf'),
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/times.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]

    font_name = 'Courier'
    font_bold = 'Courier-Bold'

    for font_path in font_paths:
        if os.path.exists(font_path):
            try:
                pdfmetrics.registerFont(TTFont('CyrillicFont', font_path))
                font_name = 'CyrillicFont'
                font_bold = 'CyrillicFont'
                break
            except:
                continue

    y = height - 50
    p.setFont(font_bold, 20)
    p.drawString(50, y, "SkyFinder - Электронный билет")
    y -= 40

    for booking in queryset:
        if y < 150:
            p.showPage()
            y = height - 50

        p.setFont(font_bold, 14)
        p.drawString(50, y, f"Бронирование №{booking.id}")
        y -= 25

        p.setFont(font_name, 12)
        p.drawString(50, y, f"Пассажир: {booking.user.username} ({booking.user.email})")
        y -= 20
        p.drawString(50, y, f"Рейс: {booking.flight.flight_number}")
        y -= 20
        p.drawString(50, y, f"Маршрут: {booking.flight.origin.city} -> {booking.flight.destination.city}")
        y -= 20
        p.drawString(50, y, f"Вылет: {booking.flight.departure_time.strftime('%d.%m.%Y %H:%M')}")
        y -= 20
        p.drawString(50, y, f"Цена: {booking.flight.price} руб.")
        y -= 20
        p.drawString(50, y, f"Статус: {'Оплачено' if booking.is_paid else 'Не оплачено'}")
        y -= 20

        services = booking.services.all()
        if services:
            p.drawString(50, y, f"Услуги: {', '.join([s.name for s in services])}")
            y -= 20

        p.drawString(50, y, f"Дата бронирования: {booking.created_at.strftime('%d.%m.%Y %H:%M')}")
        y -= 40
        p.line(50, y, width - 50, y)
        y -= 20

    p.save()
    buffer.seek(0)

    return HttpResponse(buffer, content_type='application/pdf',
                       headers={'Content-Disposition': 'attachment; filename="tickets.pdf"'})

generate_ticket_pdf.short_description = "Сгенерировать PDF-билеты"


# ============================================================
# ДЕЙСТВИЕ: ЭКСПОРТ БРОНИРОВАНИЙ В TXT
# ============================================================
def export_bookings_txt(modeladmin, request, queryset):
    content = "Экспорт бронирований SkyFinder\n"
    content += "=" * 50 + "\n\n"

    for booking in queryset:
        content += f"Бронирование №{booking.id}\n"
        content += f"Пассажир: {booking.user.username}\n"
        content += f"Рейс: {booking.flight.flight_number}\n"
        content += f"Маршрут: {booking.flight.origin.city} -> {booking.flight.destination.city}\n"
        content += f"Дата: {booking.created_at.strftime('%d.%m.%Y')}\n"
        content += "-" * 30 + "\n\n"

    response = HttpResponse(content, content_type='text/plain; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="bookings_export.txt"'
    return response

export_bookings_txt.short_description = "Экспортировать в TXT"


# ============================================================
# АДМИН-МОДЕЛИ
# ============================================================
@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'bonus_card_number', 'loyalty_level', 'personal_discount', 'total_bookings_count', 'is_active', 'date_joined')
    list_filter = ('is_active', 'is_staff', 'loyalty_level')
    search_fields = ('username', 'email')
    fieldsets = UserAdmin.fieldsets + (
        ('Бонусная программа', {'fields': ('bonus_card_number', 'loyalty_level', 'total_bookings_count', 'personal_discount')}),
    )


@admin.register(LoyaltyLevel)
class LoyaltyLevelAdmin(admin.ModelAdmin):
    list_display = ('name', 'icon', 'min_bookings', 'discount_percent', 'color')
    list_display_links = ('name',)
    search_fields = ('name',)


@admin.register(Airport)
class AirportAdmin(admin.ModelAdmin):
    list_display = ('code', 'city', 'photo_preview')
    list_display_links = ('code', 'city')
    search_fields = ('code', 'city')
    list_filter = ('city',)
    fields = ('code', 'city', 'photo')

    @admin.display(description="Фото")
    def photo_preview(self, obj):
        if obj.photo:
            return format_html('<img src="{}" style="max-height: 40px; border-radius: 4px;">', obj.photo.url)
        return "—"


@admin.register(Flight)
class FlightAdmin(SimpleHistoryAdmin, ImportExportModelAdmin):
    resource_class = FlightResource
    list_display = ('flight_number', 'route', 'departure_time', 'price', 'status_colored')
    list_filter = ('status', 'origin', 'destination')
    search_fields = ('flight_number', 'origin__city', 'destination__city')
    list_display_links = ('flight_number', 'route')
    raw_id_fields = ('origin', 'destination')

    fieldsets = (
        ('Основная информация', {
            'fields': (
                'flight_number',
                ('origin', 'destination'),
                ('departure_time', 'arrival_time'),
                'price',
                'status'
            )
        }),
        ('Дополнительно', {
            'fields': ('airline_logo', 'check_in_url'),
            'classes': ('wide',)
        }),
    )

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
    list_filter = ('price',)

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
class BookingAdmin(SimpleHistoryAdmin, ImportExportModelAdmin):
    resource_class = BookingResource
    list_display = ('id', 'user', 'flight', 'is_paid', 'created_at')
    list_filter = ('is_paid', 'flight')
    search_fields = ('user__username', 'flight__flight_number')
    list_display_links = ('id', 'user')
    raw_id_fields = ('user', 'flight')
    inlines = [BookingServiceInline]
    actions = [generate_ticket_pdf, export_bookings_txt]

    fieldsets = (
        ('Данные бронирования', {
            'fields': (('user', 'flight'), 'is_paid')
        }),
        ('Документы', {
            'fields': ('additional_document',),
        }),
    )


@admin.register(BookingService)
class BookingServiceAdmin(admin.ModelAdmin):
    list_display = ('id', 'booking', 'service', 'quantity')
    list_filter = ('service',)
    raw_id_fields = ('booking', 'service')