from django.contrib import admin

from .models import Booking, Destination, Region, Tour

admin.site.register(Region)
admin.site.register(Destination)
admin.site.register(Tour)
admin.site.register(Booking)

# Register your models here.
