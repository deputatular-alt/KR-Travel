from rest_framework import serializers

from .models import Booking, Destination, Region, Tour, validate_not_in_past
from .models import MAX_BOOKING_GUESTS, MIN_BOOKING_GUESTS


class RegionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Region
        fields = ['id', 'name', 'name_ky', 'location_count']


class DestinationSerializer(serializers.ModelSerializer):
    region = serializers.StringRelatedField(read_only=True)
    region_id = serializers.PrimaryKeyRelatedField(source='region', read_only=True)

    class Meta:
        model = Destination
        fields = ['id', 'name', 'region', 'region_id', 'tags', 'elevation', 'coordinates']


class TourSerializer(serializers.ModelSerializer):
    region = serializers.StringRelatedField(read_only=True)
    region_id = serializers.PrimaryKeyRelatedField(source='region', read_only=True)

    class Meta:
        model = Tour
        fields = [
            'id', 'name', 'region', 'region_id', 'duration', 'difficulty',
            'price', 'rating', 'review_count', 'tags',
        ]


class BookingSerializer(serializers.ModelSerializer):
    tour_name = serializers.CharField(source='tour.name', read_only=True)
    guest_name = serializers.CharField(max_length=150, trim_whitespace=True)
    email = serializers.EmailField()
    guests = serializers.IntegerField(required=False, default=1)
    date = serializers.DateField(allow_null=True, required=False)

    class Meta:
        model = Booking
        fields = [
            'id', 'tour', 'tour_name', 'guest_name', 'email',
            'guests', 'date', 'created_at',
        ]
        read_only_fields = ['id', 'tour_name', 'created_at']

    def validate_guest_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError('Укажите имя гостя.')
        return value

    def validate_email(self, value):
        return value.strip().lower()

    def validate_guests(self, value):
        if not MIN_BOOKING_GUESTS <= value <= MAX_BOOKING_GUESTS:
            raise serializers.ValidationError(
                f'Количество гостей должно быть от {MIN_BOOKING_GUESTS} до {MAX_BOOKING_GUESTS}.'
            )
        return value

    def validate_date(self, value):
        validate_not_in_past(value)
        return value
