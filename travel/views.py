from django.db import connection, DatabaseError
from rest_framework import viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from .filters import filter_destinations, filter_tours
from .models import Booking, Destination, Region, Tour
from .permissions import BookingPermission
from .serializers import BookingSerializer, DestinationSerializer, RegionSerializer, TourSerializer


class RegionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Region.objects.all()
    serializer_class = RegionSerializer
    permission_classes = [AllowAny]
    search_fields = ['name', 'name_ky']
    ordering_fields = ['name', 'location_count']
    ordering = ['name']


class DestinationViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Destination.objects.select_related('region').all()
    serializer_class = DestinationSerializer
    permission_classes = [AllowAny]
    search_fields = ['name', 'tags', 'region__name']
    ordering_fields = ['name', 'region__name']
    ordering = ['name']

    def get_queryset(self):
        return filter_destinations(super().get_queryset(), self.request.query_params)


class TourViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Tour.objects.select_related('region').all()
    serializer_class = TourSerializer
    permission_classes = [AllowAny]
    search_fields = ['name', 'tags', 'difficulty', 'region__name']
    ordering_fields = ['name', 'price', 'rating', 'review_count']
    ordering = ['-rating', 'name']

    def get_queryset(self):
        return filter_tours(super().get_queryset(), self.request.query_params)


class BookingViewSet(viewsets.ModelViewSet):
    queryset = Booking.objects.select_related('tour', 'tour__region').all()
    serializer_class = BookingSerializer
    permission_classes = [BookingPermission]
    throttle_scope = 'booking'
    http_method_names = ['get', 'post', 'head', 'options']

    def get_queryset(self):
        return super().get_queryset().order_by('-created_at')

    def get_throttles(self):
        # Only the public submission endpoint is rate-limited; staff reads are not.
        return [ScopedRateThrottle()] if self.action == 'create' else []


@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request):
    """Lightweight readiness probe for monitoring."""
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
    except DatabaseError:
        return Response({'status': 'error', 'database': 'unavailable'}, status=503)
    return Response({'status': 'ok', 'database': 'ok'})
