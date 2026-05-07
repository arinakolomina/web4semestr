# flights/templatetags/flight_tags.py
from django import template
from django.utils import timezone
from ..models import Flight

register = template.Library()

@register.simple_tag
def current_time():
    return timezone.now().strftime("%H:%M:%S")

@register.simple_tag(takes_context=True)
def user_greeting(context):
    request = context['request']
    if request.user.is_authenticated:
        return f"Привет, {request.user.username}!"
    return "Привет, Гость!"

@register.simple_tag
def get_cheap_flights(limit=3):
    # Показываем только рейсы "По расписанию" (SCH) и дешевле 5000₽
    return Flight.objects.filter(
        price__lt=5000,
        status='SCH',
        departure_time__gte=timezone.now()  # только будущие рейсы
    ).order_by('price')[:limit]