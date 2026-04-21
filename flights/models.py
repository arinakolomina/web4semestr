# flights/models.py
from django.db import models
from django.utils import timezone
from django.urls import reverse
from django.contrib.auth.models import AbstractUser


# 1. Кастомная модель пользователя
class User(AbstractUser):
    bonus_card_number = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name="Номер бонусной карты"
    )

    def __str__(self):
        return f"{self.username} ({self.email})"


# 2. Собственный менеджер
class ScheduledManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(status='SCH')


# 3. Модель Аэропорт
class Airport(models.Model):
    code = models.CharField(max_length=3, unique=True, verbose_name="Код IATA")
    city = models.CharField(max_length=64, verbose_name="Город")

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
    origin = models.ForeignKey(
        Airport,
        on_delete=models.CASCADE,
        related_name='departures',
        verbose_name="Откуда"
    )
    destination = models.ForeignKey(
        Airport,
        on_delete=models.CASCADE,
        related_name='arrivals',
        verbose_name="Куда"
    )
    departure_time = models.DateTimeField(default=timezone.now, verbose_name="Время вылета")
    arrival_time = models.DateTimeField(default=timezone.now, verbose_name="Время прилета")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Цена")
    status = models.CharField(
        max_length=3,
        choices=FlightStatus.choices,
        default=FlightStatus.SCHEDULED,
        verbose_name="Статус"
    )
    airline_logo = models.ImageField(
        upload_to='airlines/',
        blank=True,
        null=True,
        verbose_name="Логотип авиакомпании"
    )

    objects = models.Manager()
    scheduled = ScheduledManager()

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
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='bookings',
        verbose_name="Пользователь"
    )
    flight = models.ForeignKey(
        Flight,
        on_delete=models.CASCADE,
        related_name='bookings',
        verbose_name="Рейс"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата создания")
    is_paid = models.BooleanField(default=False, verbose_name="Оплачено")
    services = models.ManyToManyField(
        Service,
        through='BookingService',
        related_name='bookings',
        verbose_name="Дополнительные услуги"
    )

    def save(self, *args, **kwargs):
        if self.flight.departure_time < timezone.now():
            raise ValueError("Нельзя забронировать рейс, который уже вылетел")
        if self.flight.status == Flight.FlightStatus.CANCELLED:
            raise ValueError("Нельзя забронировать отменённый рейс")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Бронь #{self.id} - {self.user.username}"


# 7. Промежуточная модель для связи Booking-Service
class BookingService(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE)
    service = models.ForeignKey(Service, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1, verbose_name="Количество")
    added_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата добавления")

    class Meta:
        verbose_name = "Услуга в бронировании"
        verbose_name_plural = "Услуги в бронированиях"
        unique_together = ['booking', 'service']

    def __str__(self):
        return f"{self.booking} - {self.service} x{self.quantity}"