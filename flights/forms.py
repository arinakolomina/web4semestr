# flights/forms.py
from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import Booking, Service, Flight


class BookingForm(forms.ModelForm):
    comment = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3, 'placeholder': 'Дополнительные пожелания...', 'class': 'form-input'}),
        required=False,
        label="Комментарий"
    )

    class Meta:
        model = Booking
        fields = ['flight', 'services', 'comment']
        widgets = {
            'flight': forms.Select(attrs={'class': 'form-input'}),
            'services': forms.CheckboxSelectMultiple(attrs={'class': 'form-checkbox'}),
        }
        labels = {
            'flight': 'Выберите рейс',
            'services': 'Дополнительные услуги',
        }
        help_texts = {
            'flight': 'Выберите рейс из списка доступных',
            'services': 'Отметьте нужные услуги',
        }
        error_messages = {
            'flight': {
                'required': 'Пожалуйста, выберите рейс!',
            },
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
        exclude = ['description']
        fields = ['name', 'price']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Название услуги'}),
            'price': forms.NumberInput(attrs={'class': 'form-input', 'min': '0', 'step': '0.01'}),
        }
        labels = {
            'name': 'Название услуги',
            'price': 'Цена (₽)',
        }
        help_texts = {
            'price': 'Укажите цену в рублях',
        }
        error_messages = {
            'name': {'required': 'Название услуги обязательно!'},
            'price': {'required': 'Укажите цену услуги!', 'invalid': 'Введите корректную цену!'},
        }