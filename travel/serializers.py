from rest_framework import serializers

from .models import Booking, Destination, Region, Tour


class RegionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Region
        fields = ['id', 'name', 'name_ky', 'location_count']


class DestinationSerializer(serializers.ModelSerializer):
    region = serializers.StringRelatedField()

    class Meta:
        model = Destination
        fields = ['id', 'name', 'region', 'tags', 'elevation', 'coordinates']


class TourSerializer(serializers.ModelSerializer):
    region = serializers.StringRelatedField()

    class Meta:
        model = Tour
        fields = ['id', 'name', 'region', 'duration', 'difficulty', 'price', 'rating', 'review_count', 'tags']


class BookingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Booking
        fields = ['id', 'tour', 'guest_name', 'email', 'guests', 'date', 'created_at']
        read_only_fields = ['id', 'created_at']
