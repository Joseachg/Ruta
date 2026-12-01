from django.contrib import admin, messages

from .adaptadores.persistencia import SolicitudesDjango
from .aplicacion.solicitudes import revisar
from .dominio.solicitud import Estado, TransicionInvalida
from .models import EventoSolicitud, Solicitud


class HistorialInline(admin.TabularInline):
    model = EventoSolicitud
    readonly_fields = ("estado", "actor", "ocurrido_en")
    can_delete = False
    extra = 0

    def has_add_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return request.user.has_perm("solicitudes.view_solicitud") or request.user.has_perm(
            "solicitudes.change_solicitud"
        )


@admin.register(Solicitud)
class SolicitudAdmin(admin.ModelAdmin):
    list_display = ("codigo", "tramite", "titular", "estado", "creada_en")
    list_filter = ("estado", "tramite")
    search_fields = ("=codigo", "titular__username")
    readonly_fields = ("codigo", "tramite", "titular", "motivo", "estado", "creada_en")
    list_select_related = ("tramite", "titular")
    inlines = (HistorialInline,)
    actions = ("iniciar_revision", "aprobar")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.action(description="Poner en revisión", permissions=["change"])
    def iniciar_revision(self, request, queryset):
        self._revisar(request, queryset, Estado.EN_REVISION)

    @admin.action(description="Aprobar para la demostración", permissions=["change"])
    def aprobar(self, request, queryset):
        self._revisar(request, queryset, Estado.APROBADA)

    def _revisar(self, request, queryset, destino):
        repo = SolicitudesDjango()
        for codigo in queryset.values_list("codigo", flat=True).iterator():
            try:
                revisar(repo, codigo, destino, request.user.pk)
            except TransicionInvalida as error:
                self.message_user(request, f"{codigo}: {error}", messages.WARNING)
            else:
                self.message_user(request, f"{codigo}: estado actualizado.", messages.SUCCESS)
