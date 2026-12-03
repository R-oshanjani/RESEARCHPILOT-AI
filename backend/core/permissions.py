from rest_framework import permissions


class IsOwner(permissions.BasePermission):
    """Ensure the authenticated user owns the target object or its parent research."""

    def has_object_permission(self, request, view, obj):
        if hasattr(obj, "user"):
            return obj.user == request.user
        if hasattr(obj, "research") and hasattr(obj.research, "user"):
            return obj.research.user == request.user
        return False
