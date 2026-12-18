from rest_framework.permissions import SAFE_METHODS, BasePermission


def es_estudiante(usuario):
    return usuario.is_authenticated and not usuario.is_staff and not usuario.is_superuser


def puede_revisar(usuario):
    return usuario.is_authenticated and usuario.is_staff and usuario.has_perm("solicitudes.change_solicitud")


def es_revisor(usuario):
    return usuario.is_authenticated and usuario.is_staff and (
        usuario.has_perm("solicitudes.view_solicitud") or puede_revisar(usuario)
    )


class EsRevisor(BasePermission):
    message = "Tu cuenta no tiene permiso para realizar esta acción de revisión."

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return es_revisor(request.user)
        return puede_revisar(request.user)


class EsEstudiante(BasePermission):
    message = "Inicia sesión con una cuenta de estudiante para acceder a esta sección."

    def has_permission(self, request, view):
        return es_estudiante(request.user)
