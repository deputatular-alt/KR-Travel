from rest_framework import viewsets
from rest_framework.permissions import AllowAny

from .models import Booking, Destination, Region, Tour
from .serializers import BookingSerializer, DestinationSerializer, RegionSerializer, TourSerializer


class RegionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Region.objects.all()
    serializer_class = RegionSerializer
    permission_classes = [AllowAny]


class DestinationViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Destination.objects.select_related('region').all()
    serializer_class = DestinationSerializer
    permission_classes = [AllowAny]


class TourViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Tour.objects.select_related('region').all()
    serializer_class = TourSerializer
    permission_classes = [AllowAny]


class BookingViewSet(viewsets.ModelViewSet):
    queryset = Booking.objects.select_related('tour').all()
    serializer_class = BookingSerializer
    permission_classes = [AllowAny]
    http_method_names = ['get', 'post', 'head', 'options']

# Create your views here.
