from django.db import models


class Region(models.Model):
    name = models.CharField(max_length=100)
    name_ky = models.CharField(max_length=100, blank=True)
    location_count = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.name


class Destination(models.Model):
    name = models.CharField(max_length=150)
    region = models.ForeignKey(Region, related_name='destinations', on_delete=models.CASCADE)
    tags = models.CharField(max_length=255)
    elevation = models.CharField(max_length=50, blank=True)
    coordinates = models.CharField(max_length=50, blank=True)

    def __str__(self):
        return self.name


class Tour(models.Model):
    name = models.CharField(max_length=150)
    region = models.ForeignKey(Region, related_name='tours', on_delete=models.CASCADE)
    duration = models.CharField(max_length=100)
    difficulty = models.CharField(max_length=50)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    rating = models.DecimalField(max_digits=2, decimal_places=1)
    review_count = models.PositiveIntegerField(default=0)
    tags = models.CharField(max_length=255)

    def __str__(self):
        return self.name


class Booking(models.Model):
    tour = models.ForeignKey(Tour, related_name='bookings', on_delete=models.CASCADE)
    guest_name = models.CharField(max_length=150)
    email = models.EmailField()
    guests = models.PositiveIntegerField(default=1)
    date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.guest_name} - {self.tour.name}'

# Create your models here.
