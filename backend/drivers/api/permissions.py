from rest_framework import permissions


class IsAssignedDriver(permissions.BasePermission):
    message = "You are not the assigned driver for this route."

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if request.user.is_staff:
            return True
        route = view.get_object()
        return route.assigned_driver_id is not None and request.user.id == route.assigned_driver_id


class IsDriver(permissions.BasePermission):
    message = "You are not the assigned driver for this route."

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.user_type == "driver"

class IsOwner(permissions.BasePermission):
    message = "You are not the client for this route."

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        route = view.get_object()
        return request.user == route.client