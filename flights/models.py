# flights/models.py
from django.db import models
from django.utils import timezone  # ПУНКТ ЗАДАНИЯ: timezone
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

    # ПУНКТ ЗАДАНИЯ: Метод __str__ в модели
    def __str__(self):
        return f"{self.username} ({self.email})"


# 2. Собственный менеджер (для работы с QuerySet)
class ScheduledManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(status='SCH')


# 3. Модель Аэропорт
class Airport(models.Model):
    code = models.CharField(max_length=3, unique=True, verbose_name="Код IATA")
    city = models.CharField(max_length=64, verbose_name="Город")

    # ПУНКТ ЗАДАНИЯ: Метод __str__ в модели
    def __str__(self):
        return f"{self.city} ({self.code})"

    # ПУНКТ ЗАДАНИЯ: class Meta: ordering
    class Meta:
        ordering = ['city']
        verbose_name = "Аэропорт"
        verbose_name_plural = "Аэропорты"


# 4. Модель Рейс
class Flight(models.Model):
    # ПУНКТ ЗАДАНИЯ: choices в поле модели
    class FlightStatus(models.TextChoices):
        SCHEDULED = 'SCH', 'По расписанию'
        DELAYED = 'DEL', 'Задержан'
        DEPARTED = 'DEP', 'Вылетел'
        CANCELLED = 'CAN', 'Отменен'

    flight_number = models.CharField(max_length=10, unique=True, verbose_name="Номер рейса")

    # ПУНКТ ЗАДАНИЯ: related_name в модели (два варианта)
    origin = models.ForeignKey(
        Airport,
        on_delete=models.CASCADE,
        related_name='departures',  # ← related_name
        verbose_name="Откуда"
    )
    destination = models.ForeignKey(
        Airport,
        on_delete=models.CASCADE,
        related_name='arrivals',  # ← related_name
        verbose_name="Куда"
    )

    departure_time = models.DateTimeField(
        default=timezone.now,  # ПУНКТ: timezone.now
        verbose_name="Время вылета"
    )
    arrival_time = models.DateTimeField(
        default=timezone.now,
        verbose_name="Время прилета"
    )
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Цена")

    # ПУНКТ: choices
    status = models.CharField(
        max_length=3,
        choices=FlightStatus.choices,
        default=FlightStatus.SCHEDULED,
        verbose_name="Статус"
    )

    # ПУНКТ: Pillow (поле для картинок)
    airline_logo = models.ImageField(
        upload_to='airlines/',
        blank=True,
        null=True,
        verbose_name="Логотип авиакомпании"
    )

    # Подключаем менеджеры
    objects = models.Manager()  # Стандартный менеджер
    scheduled = ScheduledManager()  # ПУНКТ: собственный менеджер

    def __str__(self):
        return f"{self.flight_number}: {self.origin} → {self.destination}"

    # ПУНКТ ЗАДАНИЯ: get_absolute_url
    def get_absolute_url(self):
        return reverse('flights:flight_detail', args=[str(self.id)])

    class Meta:
        ordering = ['departure_time']
        verbose_name = "Рейс"
        verbose_name_plural = "Рейсы"


# 5. Модель для дополнительных услуг
class Service(models.Model):
    name = models.CharField(max_length=100, verbose_name="Название услуги")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Цена")
    description = models.TextField(blank=True, verbose_name="Описание")

    def __str__(self):
        return f"{self.name} ({self.price} ₽)"

    class Meta:
        verbose_name = "Услуга"
        verbose_name_plural = "Услуги"


# 6. Промежуточная модель для связи ManyToMany между Booking и Service
class BookingService(models.Model):
    booking = models.ForeignKey('Booking', on_delete=models.CASCADE)
    service = models.ForeignKey(Service, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1, verbose_name="Количество")
    added_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата добавления")

    class Meta:
        verbose_name = "Услуга в бронировании"
        verbose_name_plural = "Услуги в бронированиях"
        unique_together = ['booking', 'service']  # Нельзя добавить одну услугу дважды

    def __str__(self):
        return f"{self.booking} - {self.service} x{self.quantity}"


# 7. Модель Бронирование (обновленная)
class Booking(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='bookings',  # ← related_name
        verbose_name="Пользователь"
    )
    flight = models.ForeignKey(
        Flight,
        on_delete=models.CASCADE,
        related_name='bookings',  # ← related_name
        verbose_name="Рейс"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    is_paid = models.BooleanField(default=False, verbose_name="Оплачено")

    # ПУНКТ ЗАДАНИЯ: ManyToManyField с through
    services = models.ManyToManyField(
        Service,
        through='BookingService',
        related_name='bookings',
        verbose_name="Дополнительные услуги"
    )

    # ПУНКТ ЗАДАНИЯ: метод save()
    def save(self, *args, **kwargs):
        # Проверяем, что рейс ещё не вылетел
        if self.flight.departure_time < timezone.now():
            raise ValueError("Нельзя забронировать рейс, который уже вылетел")
        # Проверяем, что рейс не отменён
        if self.flight.status == Flight.FlightStatus.CANCELLED:
            raise ValueError("Нельзя забронировать отменённый рейс")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.user} - {self.flight.flight_number}"