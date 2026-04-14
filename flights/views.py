# flights/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db.models import Avg, Count, Q, Prefetch
from django.utils import timezone
from django.contrib import messages
from .models import Flight, Airport, Booking, Service, BookingService
from .forms import BookingForm, ServiceForm


def index(request):
    # ПУНКТ ЗАДАНИЯ: select_related()
    moscow_flights = Flight.objects.select_related('origin', 'destination').filter(
        origin__city__icontains='Москва'
    ).order_by('departure_time')[:5]

    active_flights = Flight.objects.exclude(status=Flight.FlightStatus.CANCELLED)
    avg_price = active_flights.aggregate(Avg('price'))
    scheduled_flights = Flight.scheduled.all()[:3]
    expensive_flights = Flight.objects.filter(price__gt=5000)[:3]

    context = {
        'moscow_flights': moscow_flights,
        'avg_price': avg_price['price__avg'],
        'scheduled_flights': scheduled_flights,
        'expensive_flights': expensive_flights,
    }
    return render(request, 'flights/index.html', context)


def flight_list(request):
    flights = Flight.objects.select_related('origin', 'destination').all().order_by('price')

    paginator = Paginator(flights, 5)
    page = request.GET.get('page')
    try:
        flights_page = paginator.page(page)
    except PageNotAnInteger:
        flights_page = paginator.page(1)
    except EmptyPage:
        flights_page = paginator.page(paginator.num_pages)

    return render(request, 'flights/flight_list.html', {'flights': flights_page})


def flight_detail(request, pk):
    # ПУНКТ ЗАДАНИЯ: prefetch_related()
    flight = get_object_or_404(
        Flight.objects.prefetch_related(
            Prefetch('bookings', queryset=Booking.objects.filter(is_paid=True))
        ),
        pk=pk
    )

    paid_bookings = flight.bookings.filter(is_paid=True)

    return render(request, 'flights/flight_detail.html', {
        'flight': flight,
        'paid_count': paid_bookings.count()
    })


# ПУНКТ ЗАДАНИЯ: Создание, редактирование, удаление бронирований
def booking_create(request):
    if request.method == 'POST':
        form = BookingForm(request.POST)
        if form.is_valid():
            booking = form.save(commit=False)  # ПУНКТ ЗАДАНИЯ: commit=False
            booking.user = request.user
            # ПУНКТ ЗАДАНИЯ: def save с commit=True
            booking.save()  # Здесь вызывается метод save() модели с commit=True
            form.save_m2m()  # Сохраняем связи ManyToMany
            messages.success(request, 'Бронирование успешно создано!')
            return redirect('flights:booking_detail', pk=booking.pk)
    else:
        form = BookingForm()

    return render(request, 'flights/booking_form.html', {'form': form, 'title': 'Создание бронирования'})


def booking_detail(request, pk):
    # ПУНКТ: select_related для оптимизации
    booking = get_object_or_404(
        Booking.objects.select_related('user', 'flight__origin', 'flight__destination')
        .prefetch_related('services'),
        pk=pk
    )
    return render(request, 'flights/booking_detail.html', {'booking': booking})


def booking_edit(request, pk):
    booking = get_object_or_404(Booking, pk=pk)

    if request.method == 'POST':
        form = BookingForm(request.POST, instance=booking)
        if form.is_valid():
            form.save()
            messages.success(request, 'Бронирование обновлено!')
            return redirect('flights:booking_detail', pk=booking.pk)
    else:
        form = BookingForm(instance=booking)

    return render(request, 'flights/booking_form.html', {'form': form, 'title': 'Редактирование бронирования'})


def booking_delete(request, pk):
    booking = get_object_or_404(Booking, pk=pk)

    if request.method == 'POST':
        booking.delete()
        messages.success(request, 'Бронирование удалено!')
        return redirect('flights:booking_list')

    return render(request, 'flights/booking_confirm_delete.html', {'booking': booking})


def booking_list(request):
    bookings = Booking.objects.select_related('user', 'flight').all().order_by('-created_at')
    return render(request, 'flights/booking_list.html', {'bookings': bookings})


# CRUD для услуг
def service_list(request):
    services = Service.objects.all()
    return render(request, 'flights/service_list.html', {'services': services})


def service_create(request):
    if request.method == 'POST':
        form = ServiceForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Услуга создана!')
            return redirect('flights:service_list')
    else:
        form = ServiceForm()

    return render(request, 'flights/service_form.html', {'form': form, 'title': 'Добавление услуги'})


def service_edit(request, pk):
    service = get_object_or_404(Service, pk=pk)

    if request.method == 'POST':
        form = ServiceForm(request.POST, instance=service)
        if form.is_valid():
            form.save()
            messages.success(request, 'Услуга обновлена!')
            return redirect('flights:service_list')
    else:
        form = ServiceForm(instance=service)

    return render(request, 'flights/service_form.html', {'form': form, 'title': 'Редактирование услуги'})


def service_delete(request, pk):
    service = get_object_or_404(Service, pk=pk)

    if request.method == 'POST':
        service.delete()
        messages.success(request, 'Услуга удалена!')
        return redirect('flights:service_list')

    return render(request, 'flights/service_confirm_delete.html', {'service': service})