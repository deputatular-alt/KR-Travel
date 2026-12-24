from rest_framework.permissions import BasePermission


class BookingPermission(BasePermission):
    """Allow anonymous booking creation, but restrict reading bookings to staff."""

    message = 'Просмотр бронирований доступен только сотрудникам.'

    def has_permission(self, request, view):
        if getattr(view, 'action', None) == 'create':
            return True
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)
