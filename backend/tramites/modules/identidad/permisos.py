from rest_framework.permissions import BasePermission


def es_estudiante(usuario):
    return usuario.is_authenticated and not usuario.is_staff and not usuario.is_superuser


class EsEstudiante(BasePermission):
    message = "Inicia sesión con una cuenta de estudiante para acceder a esta sección."

    def has_permission(self, request, view):
        return es_estudiante(request.user)
