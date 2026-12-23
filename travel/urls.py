from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import BookingViewSet, DestinationViewSet, RegionViewSet, TourViewSet

router = DefaultRouter()
router.register('regions', RegionViewSet)
router.register('destinations', DestinationViewSet)
router.register('tours', TourViewSet)
router.register('bookings', BookingViewSet)

urlpatterns = [path('', include(router.urls))]
