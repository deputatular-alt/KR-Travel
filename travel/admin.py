from django.contrib import admin

from .models import Booking, Destination, Region, Tour

admin.site.site_header = 'Администрирование Kyrgyzstan Travel'
admin.site.site_title = 'Панель администратора'
admin.site.index_title = 'Управление содержимым сайта'


@admin.register(Region)
class RegionAdmin(admin.ModelAdmin):
    list_display = ('name', 'name_ky', 'location_count')
    search_fields = ('name', 'name_ky')
    ordering = ('name',)
    list_per_page = 50


@admin.register(Destination)
class DestinationAdmin(admin.ModelAdmin):
    list_display = ('name', 'region', 'elevation', 'tags')
    list_filter = ('region',)
    search_fields = ('name', 'region__name', 'tags')
    list_select_related = ('region',)
    ordering = ('name',)
    list_per_page = 50


@admin.register(Tour)
class TourAdmin(admin.ModelAdmin):
    list_display = ('name', 'region', 'price', 'difficulty', 'rating', 'review_count')
    list_filter = ('region', 'difficulty')
    search_fields = ('name', 'region__name', 'tags')
    list_select_related = ('region',)
    ordering = ('-rating', 'name')
    list_per_page = 50


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('guest_name', 'tour', 'email', 'guests', 'date', 'total_price', 'created_at')
    list_filter = ('date', 'created_at')
    search_fields = ('guest_name', 'email', 'tour__name')
    list_select_related = ('tour', 'tour__region')
    date_hierarchy = 'created_at'
    readonly_fields = ('created_at',)
    ordering = ('-created_at',)
    list_per_page = 50
