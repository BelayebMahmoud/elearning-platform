"""Role-based permission classes used across the REST API."""

from rest_framework.permissions import SAFE_METHODS, BasePermission


class _RolePermission(BasePermission):
    roles: tuple[str, ...] = ()

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.role in self.roles)


class IsStudent(_RolePermission):
    roles = ("STUDENT",)


class IsTutor(_RolePermission):
    roles = ("TUTOR",)


class IsAdmin(_RolePermission):
    roles = ("ADMIN",)


class IsTutorOrAdmin(_RolePermission):
    roles = ("TUTOR", "ADMIN")


class ReadOnlyOrTutorOrAdmin(BasePermission):
    """Any authenticated user can read; only tutors/admins can write."""

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        return request.method in SAFE_METHODS or request.user.role in ("TUTOR", "ADMIN")


class IsCourseOwnerOrAdmin(BasePermission):
    """Object-level check: the object's course must be taught by the user."""

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        user = request.user
        if user.is_admin_role:
            return True
        course = getattr(obj, "course", obj)
        return course.tutor_id == user.id
