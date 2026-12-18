from django import forms
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, redirect
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils.html import format_html
import json

from modules.documentos.pdf import descargar_pdf

from .adaptadores.persistencia import SolicitudesDjango
from .aplicacion.solicitudes import observar, revisar
from .dominio.solicitud import Estado, TransicionInvalida
from .models import AdjuntoSolicitud, EventoSolicitud, Solicitud


class ObservacionForm(forms.Form):
    observacion = forms.CharField(
        label="¿Qué debe corregir el estudiante?",
        max_length=500,
        widget=forms.Textarea(attrs={"rows": 4}),
    )


ACCIONES_DE_EXPEDIENTE = {
    "poner-en-revision": (Estado.EN_REVISION, "Poner en revisión"),
    "aprobar": (Estado.APROBADA, "Aprobar solicitud"),
}


class HistorialInline(admin.TabularInline):
    model = EventoSolicitud
    readonly_fields = ("estado", "actor", "ocurrido_en", "observacion", "documento", "analisis_ia")
    can_delete = False
    extra = 0

    def has_add_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return request.user.has_perm("solicitudes.view_solicitud") or request.user.has_perm(
            "solicitudes.change_solicitud"
        )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("adjunto")

    @admin.display(description="PDF privado")
    def documento(self, evento):
        adjunto = getattr(evento, "adjunto", None)
        if adjunto is None:
            return "—"
        url = reverse("admin:solicitudes_descargar_adjunto", args=[evento.solicitud_id, adjunto.pk])
        return format_html('<a href="{}">{}</a>', url, adjunto.nombre)

    @admin.display(description="Análisis de IA de esta versión")
    def analisis_ia(self, evento):
        adjunto = getattr(evento, "adjunto", None)
        if adjunto is None or adjunto.analisis is None:
            return "Sin análisis. Disponible para revisión humana."
        return format_html(
            '<pre style="white-space:pre-wrap;max-width:36rem">{}</pre>',
            json.dumps(adjunto.analisis, ensure_ascii=False, indent=2),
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

    def get_urls(self):
        return [
            path(
                "<uuid:codigo>/accion/<slug:accion>/",
                self.admin_site.admin_view(self.confirmar_accion),
                name="solicitudes_confirmar_accion",
            ),
            path(
                "<uuid:codigo>/observar/",
                self.admin_site.admin_view(self.registrar_observacion),
                name="solicitudes_observar",
            ),
            path(
                "<uuid:codigo>/adjuntos/<uuid:adjunto>/",
                self.admin_site.admin_view(self.descargar_adjunto),
                name="solicitudes_descargar_adjunto",
            ),
        ] + super().get_urls()

    def get_readonly_fields(self, request, obj=None):
        campos = super().get_readonly_fields(request, obj)
        if obj and self.has_change_permission(request, obj):
            if obj.estado in (Estado.ENVIADA, Estado.SUBSANADA):
                return ("enlace_revision", *campos)
            if obj.estado == Estado.EN_REVISION:
                return ("enlace_aprobacion", "enlace_observacion", *campos)
        return campos

    def enlace_accion(self, solicitud, accion):
        url = reverse("admin:solicitudes_confirmar_accion", args=[solicitud.pk, accion])
        return format_html('<a class="button" href="{}">{}</a>', url, ACCIONES_DE_EXPEDIENTE[accion][1])

    @admin.display(description="Siguiente acción")
    def enlace_revision(self, solicitud):
        return self.enlace_accion(solicitud, "poner-en-revision")

    @admin.display(description="Resolución")
    def enlace_aprobacion(self, solicitud):
        return self.enlace_accion(solicitud, "aprobar")

    @admin.display(description="Observación")
    def enlace_observacion(self, solicitud):
        url = reverse("admin:solicitudes_observar", args=[solicitud.pk])
        return format_html('<a href="{}">Registrar observación</a>', url)

    def confirmar_accion(self, request, codigo, accion):
        if request.method not in ("GET", "POST"):
            return HttpResponseNotAllowed(["GET", "POST"])
        seleccion = ACCIONES_DE_EXPEDIENTE.get(accion)
        if seleccion is None:
            raise Http404
        solicitud = get_object_or_404(self.get_queryset(request), pk=codigo)
        if not self.has_change_permission(request, solicitud):
            raise PermissionDenied

        destino, titulo = seleccion
        if request.method == "POST":
            try:
                revisar(SolicitudesDjango(), codigo, destino, request.user.pk)
            except TransicionInvalida as error:
                self.message_user(request, str(error), messages.WARNING)
            else:
                self.message_user(request, "Estado actualizado.", messages.SUCCESS)
            return redirect("admin:solicitudes_solicitud_change", codigo)

        context = {
            **self.admin_site.each_context(request),
            "title": titulo,
            "solicitud": solicitud,
            "volver": reverse("admin:solicitudes_solicitud_change", args=[codigo]),
        }
        return TemplateResponse(request, "admin/solicitudes/confirmar_accion.html", context)

    def registrar_observacion(self, request, codigo):
        solicitud = get_object_or_404(self.get_queryset(request), pk=codigo)
        if not self.has_change_permission(request, solicitud):
            raise PermissionDenied

        form = ObservacionForm(request.POST if request.method == "POST" else None)
        if request.method == "POST" and form.is_valid():
            try:
                observar(SolicitudesDjango(), codigo, request.user.pk, form.cleaned_data["observacion"])
            except TransicionInvalida as error:
                form.add_error(None, str(error))
            else:
                self.message_user(request, "Se registró la observación.", messages.SUCCESS)
                return redirect("admin:solicitudes_solicitud_change", codigo)

        context = {
            **self.admin_site.each_context(request),
            "title": "Registrar observación",
            "solicitud": solicitud,
            "form": form,
            "volver": reverse("admin:solicitudes_solicitud_change", args=[codigo]),
        }
        return TemplateResponse(request, "admin/solicitudes/observar.html", context)

    def descargar_adjunto(self, request, codigo, adjunto):
        solicitud = get_object_or_404(self.get_queryset(request), pk=codigo)
        if not self.has_view_or_change_permission(request, solicitud):
            raise PermissionDenied
        documento = get_object_or_404(AdjuntoSolicitud, pk=adjunto, evento__solicitud=solicitud)
        return descargar_pdf(documento.archivo, documento.nombre)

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
