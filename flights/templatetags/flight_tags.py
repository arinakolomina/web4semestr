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
    return Flight.objects.filter(price__lt=5000).order_by('price')[:limit]