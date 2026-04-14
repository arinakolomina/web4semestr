# flights/templatetags/flight_tags.py
from django import template
from django.utils import timezone
from ..models import Flight

register = template.Library()

#  Создание  шаблонного тега
@register.simple_tag
def current_time():
    """Возвращает текущее время в формате ЧЧ:ММ:СС"""
    return timezone.now().strftime("%H:%M:%S")

#  Создание шаблонного тега с контекстными переменными
@register.simple_tag(takes_context=True)
def user_greeting(context):
    """Показывает приветствие в зависимости от авторизации пользователя"""
    request = context['request']
    if request.user.is_authenticated:
        return f"Привет, {request.user.username}!"
    return "Привет, Гость! Войдите для бронирования."

#  Создание шаблонного тега, возвращающего набор запросов
@register.simple_tag
def get_cheap_flights(limit=3):
    """Возвращает указанное количество самых дешёвых рейсов (до 5000₽)"""
    return Flight.objects.filter(price__lt=5000).order_by('price')[:limit]