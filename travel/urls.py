from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    BookingViewSet,
    DestinationViewSet,
    RegionViewSet,
    TourViewSet,
    health_check,
)

router = DefaultRouter()
router.register('regions', RegionViewSet)
router.register('destinations', DestinationViewSet)
router.register('tours', TourViewSet)
router.register('bookings', BookingViewSet)

urlpatterns = [
    path('health/', health_check, name='health-check'),
    path('', include(router.urls)),
]
