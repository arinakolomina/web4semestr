# flights/models.py
from django.db import models
from django.utils import timezone
from django.urls import reverse
from django.contrib.auth.models import AbstractUser
from simple_history.models import HistoricalRecords


# ============================================================
# БИЗНЕС-ЛОГИКА: Уровни лояльности
# ============================================================
class LoyaltyLevel(models.Model):
    """Уровни программы лояльности"""
    name = models.CharField(max_length=50, verbose_name="Название уровня")
    min_bookings = models.PositiveIntegerField(default=0, verbose_name="Минимум бронирований")
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name="Скидка %")
    color = models.CharField(max_length=20, default='#6c757d', verbose_name="Цвет уровня")
    icon = models.CharField(max_length=10, default='⭐', verbose_name="Иконка")

    def __str__(self):
        return f"{self.icon} {self.name} (скидка {self.discount_percent}%)"

    class Meta:
        verbose_name = "Уровень лояльности"
        verbose_name_plural = "Уровни лояльности"
        ordering = ['min_bookings']


# ============================================================
# 1. Кастомная модель пользователя
# ============================================================
class User(AbstractUser):
    bonus_card_number = models.CharField(max_length=20, blank=True, null=True, verbose_name="Номер бонусной карты")
    loyalty_level = models.ForeignKey(
        LoyaltyLevel, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Уровень лояльности"
    )
    total_bookings_count = models.PositiveIntegerField(default=0, verbose_name="Всего бронирований")
    personal_discount = models.DecimalField(max_digits=5, decimal_places=2, default=0, verbose_name="Персональная скидка %")

    def __str__(self):
        return f"{self.username} ({self.email})"

    def update_loyalty(self):
        count = self.bookings.filter(is_paid=True).count()
        self.total_bookings_count = count
        levels = LoyaltyLevel.objects.filter(min_bookings__lte=count).order_by('-min_bookings')
        if levels.exists():
            self.loyalty_level = levels.first()
            self.personal_discount = self.loyalty_level.discount_percent
        else:
            self.loyalty_level = None
            self.personal_discount = 0
        self.save()

    def get_final_price(self, base_price):
        if self.personal_discount > 0:
            return float(base_price) * (100 - float(self.personal_discount)) / 100
        return float(base_price)

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"


# 2. Собственный менеджер
class ScheduledManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(status='SCH')


# 3. Модель Аэропорт (с фото)
class Airport(models.Model):
    code = models.CharField(max_length=3, unique=True, verbose_name="Код IATA")
    city = models.CharField(max_length=64, verbose_name="Город")
    photo = models.ImageField(upload_to='cities/', blank=True, null=True, verbose_name="Фото города")

    def __str__(self):
        return f"{self.city} ({self.code})"

    class Meta:
        ordering = ['city']
        verbose_name = "Аэропорт"
        verbose_name_plural = "Аэропорты"


# 4. Модель Рейс
class Flight(models.Model):
    class FlightStatus(models.TextChoices):
        SCHEDULED = 'SCH', 'По расписанию'
        DELAYED = 'DEL', 'Задержан'
        DEPARTED = 'DEP', 'Вылетел'
        CANCELLED = 'CAN', 'Отменен'

    flight_number = models.CharField(max_length=10, unique=True, verbose_name="Номер рейса")
    origin = models.ForeignKey(Airport, on_delete=models.CASCADE, related_name='departures', verbose_name="Откуда")
    destination = models.ForeignKey(Airport, on_delete=models.CASCADE, related_name='arrivals', verbose_name="Куда")
    departure_time = models.DateTimeField(default=timezone.now, verbose_name="Время вылета")
    arrival_time = models.DateTimeField(default=timezone.now, verbose_name="Время прилета")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Цена")
    status = models.CharField(max_length=3, choices=FlightStatus.choices, default=FlightStatus.SCHEDULED, verbose_name="Статус")
    airline_logo = models.ImageField(upload_to='airlines/', blank=True, null=True, verbose_name="Логотип авиакомпании")
    check_in_url = models.URLField(blank=True, null=True, verbose_name="Ссылка на онлайн-регистрацию")

    objects = models.Manager()
    scheduled = ScheduledManager()

    # Сохранение истории изменений
    history = HistoricalRecords()

    def __str__(self):
        return f"{self.flight_number}: {self.origin} → {self.destination}"

    def get_absolute_url(self):
        return reverse('flights:flight_detail', args=[str(self.id)])

    class Meta:
        ordering = ['departure_time']
        verbose_name = "Рейс"
        verbose_name_plural = "Рейсы"


# 5. Модель Услуга
class Service(models.Model):
    name = models.CharField(max_length=100, verbose_name="Название услуги")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Цена")
    description = models.TextField(blank=True, verbose_name="Описание")

    def __str__(self):
        return f"{self.name} ({self.price} ₽)"

    class Meta:
        verbose_name = "Услуга"
        verbose_name_plural = "Услуги"


# 6. Модель Бронирование
class Booking(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings', verbose_name="Пользователь")
    flight = models.ForeignKey(Flight, on_delete=models.CASCADE, related_name='bookings', verbose_name="Рейс")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    is_paid = models.BooleanField(default=False, verbose_name="Оплачено")
    services = models.ManyToManyField(
        Service, through='BookingService', related_name='bookings',
        verbose_name="Дополнительные услуги", blank=True
    )
    additional_document = models.FileField(upload_to='documents/', blank=True, null=True, verbose_name="Дополнительный документ")

    # Сохранение истории изменений
    history = HistoricalRecords()

    def save(self, *args, **kwargs):
        if self.flight.departure_time < timezone.now():
            raise ValueError("Нельзя забронировать рейс, который уже вылетел")
        if self.flight.status == Flight.FlightStatus.CANCELLED:
            raise ValueError("Нельзя забронировать отменённый рейс")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Бронь #{self.id} - {self.user.username}"

    class Meta:
        verbose_name = "Бронирование"
        verbose_name_plural = "Бронирования"


# 7. Промежуточная модель для связи Booking-Service
class BookingService(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, verbose_name="Бронирование")
    service = models.ForeignKey(Service, on_delete=models.CASCADE, verbose_name="Услуга")
    quantity = models.PositiveIntegerField(default=1, verbose_name="Количество")
    added_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата добавления")

    class Meta:
        verbose_name = "Услуга в бронировании"
        verbose_name_plural = "Услуги в бронированиях"
        unique_together = ['booking', 'service']

    def __str__(self):
        return f"{self.booking} - {self.service} x{self.quantity}"