from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

MIN_BOOKING_GUESTS = 1
MAX_BOOKING_GUESTS = 20


def validate_not_in_past(value):
    """Reject dates earlier than today."""
    if value is not None and value < timezone.localdate():
        raise ValidationError('Дата поездки не может быть в прошлом.')


class Region(models.Model):
    name = models.CharField('Название региона', max_length=100)
    name_ky = models.CharField('Название на кыргызском', max_length=100, blank=True)
    location_count = models.PositiveIntegerField('Количество мест', default=0)

    class Meta:
        verbose_name = 'регион'
        verbose_name_plural = 'регионы'
        ordering = ['name']

    def __str__(self):
        return self.name


class Destination(models.Model):
    name = models.CharField('Название', max_length=150)
    region = models.ForeignKey(Region, verbose_name='Регион', related_name='destinations', on_delete=models.CASCADE)
    tags = models.CharField('Теги', max_length=255)
    elevation = models.CharField('Высота над уровнем моря, м', max_length=50, blank=True)
    coordinates = models.CharField('Координаты', max_length=50, blank=True)

    class Meta:
        verbose_name = 'достопримечательность'
        verbose_name_plural = 'достопримечательности'
        ordering = ['name']
        indexes = [
            models.Index(fields=['region', 'name'], name='dest_region_name_idx'),
        ]

    def __str__(self):
        return self.name


class Tour(models.Model):
    name = models.CharField('Название тура', max_length=150)
    region = models.ForeignKey(Region, verbose_name='Регион', related_name='tours', on_delete=models.CASCADE)
    duration = models.CharField('Продолжительность', max_length=100)
    difficulty = models.CharField('Сложность', max_length=50)
    price = models.DecimalField(
        'Цена, USD',
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    rating = models.DecimalField(
        'Рейтинг',
        max_digits=2,
        decimal_places=1,
        validators=[MinValueValidator(0), MaxValueValidator(5)],
    )
    review_count = models.PositiveIntegerField('Количество отзывов', default=0)
    tags = models.CharField('Теги', max_length=255)

    class Meta:
        verbose_name = 'тур'
        verbose_name_plural = 'туры'
        ordering = ['-rating', 'name']
        indexes = [
            models.Index(fields=['region', 'price'], name='tour_region_price_idx'),
        ]

    def __str__(self):
        return self.name


class Booking(models.Model):
    tour = models.ForeignKey(Tour, verbose_name='Тур', related_name='bookings', on_delete=models.CASCADE)
    guest_name = models.CharField('Имя гостя', max_length=150)
    email = models.EmailField('Электронная почта')
    guests = models.PositiveIntegerField(
        'Количество гостей',
        default=1,
        validators=[MinValueValidator(MIN_BOOKING_GUESTS), MaxValueValidator(MAX_BOOKING_GUESTS)],
    )
    date = models.DateField(
        'Дата поездки',
        null=True,
        blank=True,
        validators=[validate_not_in_past],
    )
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)

    class Meta:
        verbose_name = 'бронирование'
        verbose_name_plural = 'бронирования'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at'], name='booking_created_idx'),
        ]

    def __str__(self):
        return f'{self.guest_name} - {self.tour.name}'

    def clean(self):
        super().clean()
        validate_not_in_past(self.date)
        if self.guests is not None and not (MIN_BOOKING_GUESTS <= self.guests <= MAX_BOOKING_GUESTS):
            raise ValidationError({
                'guests': f'Количество гостей должно быть от {MIN_BOOKING_GUESTS} до {MAX_BOOKING_GUESTS}.'
            })

    @property
    def total_price(self):
        """Estimated total cost of the booking in USD."""
        if self.tour_id is None:
            return None
        return self.tour.price * self.guests
