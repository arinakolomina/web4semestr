# flights/views.py
from django.shortcuts import render, get_object_or_404
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db.models import Avg, Count, Q, Sum, Min, Max
from django.utils import timezone
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.http import HttpResponseRedirect, Http404
from django.urls import reverse
from .models import Flight, Airport, Booking, Service, User, LoyaltyLevel
from .forms import BookingForm, ServiceForm


def index(request):
    """Главная страница с виджетами"""
    visits = request.session.get('visits', 0)
    visits += 1
    request.session['visits'] = visits
    request.session['last_visit'] = timezone.now().strftime("%d.%m.%Y %H:%M")

    # ============================================================
    # ВИДЖЕТ 1: "Популярные направления" (агрегация COUNT + TOP-3)
    # ============================================================
    popular_destinations = Flight.objects.filter(
        status='SCH',
        departure_time__gte=timezone.now()
    ).values(
        'destination__city',
        'destination__code',
        'destination__photo',  # Добавлено фото
        'destination_id'
    ).annotate(
        flight_count=Count('id')
    ).order_by('-flight_count')[:3]

    # ============================================================
    # ВИДЖЕТ 2: "Горячие предложения"
    # ============================================================
    min_price = Flight.objects.filter(
        status='SCH', departure_time__gte=timezone.now()
    ).aggregate(Min('price'))['price__min']

    hot_deals = Flight.objects.select_related('origin', 'destination').filter(
        status='SCH',
        departure_time__gte=timezone.now(),
        price__lte=float(min_price) * 1.5 if min_price else 10000
    ).order_by('price')[:3]


    # ВИДЖЕТ 3: "Рейтинг путешественников"

    top_users = User.objects.annotate(
        paid_bookings=Count('bookings', filter=Q(bookings__is_paid=True))
    ).filter(
        paid_bookings__gt=0
    ).select_related('loyalty_level').order_by('-paid_bookings')[:5]


    # ОБЩАЯ СТАТИСТИКА

    stats = Flight.objects.filter(status='SCH').aggregate(
        total_flights=Count('id'),
        avg_price=Avg('price'),
        min_price=Min('price'),
        max_price=Max('price')
    )

    user_discount = 0
    if request.user.is_authenticated:
        request.user.update_loyalty()
        user_discount = request.user.personal_discount

    context = {
        'popular_destinations': popular_destinations,
        'hot_deals': hot_deals,
        'top_users': top_users,
        'stats': stats,
        'visits': visits,
        'user_discount': user_discount,
    }
    return render(request, 'flights/index.html', context)


def flight_detail(request, pk):
    """Страница конкретного рейса"""
    flight = get_object_or_404(Flight.objects.select_related('origin', 'destination'), pk=pk)

    similar_flights = Flight.objects.filter(
        destination=flight.destination,
        status='SCH',
        departure_time__gte=timezone.now()
    ).exclude(pk=flight.pk).order_by('price')[:4]

    bookings = flight.bookings.select_related('user').filter(is_paid=True)[:5]

    return render(request, 'flights/flight_detail.html', {
        'flight': flight,
        'similar_flights': similar_flights,
        'bookings': bookings,
    })


def flight_list(request):
    """Поиск и список рейсов"""
    flights = Flight.objects.select_related('origin', 'destination').filter(
        departure_time__gte=timezone.now()
    )

    search = request.GET.get('search', '')
    if search:
        flights = flights.filter(
            Q(origin__city__icontains=search) |
            Q(destination__city__icontains=search) |
            Q(flight_number__icontains=search)
        )

    flights = flights.order_by('price')
    total = flights.count()

    paginator = Paginator(flights, 10)
    page = request.GET.get('page')
    try:
        flights_page = paginator.page(page)
    except PageNotAnInteger:
        flights_page = paginator.page(1)
    except EmptyPage:
        flights_page = paginator.page(paginator.num_pages)

    return render(request, 'flights/flight_list.html', {
        'flights': flights_page,
        'search': search,
        'total': total,
    })


@login_required
def booking_create(request):
    """Создание бронирования с применением скидки"""
    if request.method == 'POST':
        form = BookingForm(request.POST)
        if form.is_valid():
            booking = form.save(commit=False)
            booking.user = request.user
            booking.save()
            form.save_m2m()
            request.user.update_loyalty()
            messages.success(request, 'Бронирование создано!')
            url = reverse('flights:booking_detail', kwargs={'pk': booking.pk})
            return HttpResponseRedirect(url)
    else:
        form = BookingForm()

    user_discount = request.user.personal_discount if request.user.is_authenticated else 0
    return render(request, 'flights/booking_form.html', {
        'form': form,
        'title': 'Создание бронирования',
        'user_discount': user_discount,
    })


@login_required
def booking_detail(request, pk):
    booking = get_object_or_404(Booking.objects.select_related('user', 'flight__origin', 'flight__destination').prefetch_related('services'), pk=pk)
    final_price = request.user.get_final_price(booking.flight.price) if request.user.is_authenticated else booking.flight.price
    return render(request, 'flights/booking_detail.html', {
        'booking': booking,
        'final_price': final_price,
    })


@login_required
def booking_edit(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    if request.method == 'POST':
        Booking.objects.filter(pk=pk).update(is_paid=request.POST.get('is_paid', False))
        request.user.update_loyalty()
        messages.success(request, 'Статус обновлён!')
        url = reverse('flights:booking_detail', kwargs={'pk': pk})
        return HttpResponseRedirect(url)
    return render(request, 'flights/booking_edit.html', {'booking': booking})


@login_required
def booking_delete(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    if request.method == 'POST':
        booking.delete()
        request.user.update_loyalty()
        messages.success(request, 'Бронирование удалено!')
        url = reverse('flights:booking_list')
        return HttpResponseRedirect(url)
    return render(request, 'flights/booking_confirm_delete.html', {'booking': booking})


@login_required
def booking_list(request):
    bookings = Booking.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'flights/booking_list.html', {'bookings': bookings})


def service_list(request):
    services = Service.objects.all()
    return render(request, 'flights/service_list.html', {'services': services})


@login_required
def service_create(request):
    if request.method == 'POST':
        form = ServiceForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Услуга создана!')
            url = reverse('flights:service_list')
            return HttpResponseRedirect(url)
    else:
        form = ServiceForm()
    return render(request, 'flights/service_form.html', {'form': form, 'title': 'Добавление услуги'})


@login_required
def service_edit(request, pk):
    service = get_object_or_404(Service, pk=pk)
    if request.method == 'POST':
        form = ServiceForm(request.POST, instance=service)
        if form.is_valid():
            form.save()
            messages.success(request, 'Услуга обновлена!')
            url = reverse('flights:service_list')
            return HttpResponseRedirect(url)
    else:
        form = ServiceForm(instance=service)
    return render(request, 'flights/service_form.html', {'form': form, 'title': 'Редактирование услуги'})


@login_required
def service_delete(request, pk):
    service = get_object_or_404(Service, pk=pk)
    if request.method == 'POST':
        service.delete()
        messages.success(request, 'Услуга удалена!')
        url = reverse('flights:service_list')
        return HttpResponseRedirect(url)
    return render(request, 'flights/service_confirm_delete.html', {'service': service})