# flights/forms.py
from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import Booking, Service, Flight


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ['flight', 'services']
        widgets = {
            'flight': forms.Select(attrs={'class': 'form-control'}),
            'services': forms.CheckboxSelectMultiple(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'flight': 'Выберите рейс',
            'services': 'Дополнительные услуги',
        }

    def clean_flight(self):
        flight = self.cleaned_data.get('flight')
        if flight and flight.departure_time < timezone.now():
            raise ValidationError("Нельзя забронировать рейс, который уже вылетел!")
        if flight and flight.status == 'CAN':
            raise ValidationError("Этот рейс отменён!")
        return flight


class ServiceForm(forms.ModelForm):
    class Meta:
        model = Service
        fields = ['name', 'price', 'description']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Название услуги'}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'min': '0', 'step': '0.01'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Описание услуги'}),
        }
        labels = {
            'name': 'Название',
            'price': 'Цена (₽)',
            'description': 'Описание',
        }