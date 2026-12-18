from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from .models import PerfilAcademico
from .permisos import EsRevisor

MATRICULA = "constancia-matricula"


class Curso(serializers.Serializer):
    codigo = serializers.CharField(max_length=15)
    nombre = serializers.CharField(max_length=85)
    categoria = serializers.CharField(max_length=10)
    creditos = serializers.IntegerField(min_value=1, max_value=30)


class Ficha(serializers.ModelSerializer):
    cursos = Curso(many=True, allow_empty=False, max_length=20)
    semestre = serializers.RegexField(r"^\d{4}-[0-9]$", error_messages={"invalid": "Usa un semestre como 2026-2."})
    codigo = serializers.RegexField(r"^[\w.-]{3,20}$", error_messages={"invalid": "Código de 3 a 20 caracteres sin espacios."})

    def validate_codigo(self, valor):
        return valor.upper()

    def validate_cursos(self, cursos):
        if len({curso["codigo"].upper() for curso in cursos}) != len(cursos):
            raise ValidationError("Hay códigos de asignatura repetidos.")
        return cursos

    class Meta:
        model = PerfilAcademico
        fields = ["nombres", "codigo", "carrera", "semestre", "cursos"]


def ficha_de(usuario):
    ficha = getattr(usuario, "perfil", None)
    return Ficha(ficha).data if ficha else None


@never_cache
@api_view(["GET"])
def mi_perfil(request):
    return Response({"ficha": ficha_de(request.user)})


@never_cache
@api_view(["GET", "POST"])
@permission_classes([EsRevisor])
def estudiantes(request):
    if not request.user.has_perm("identidad.change_perfilacademico") or not request.user.has_perm("solicitudes.change_solicitud"):
        raise PermissionDenied()
    alumnos = get_user_model().objects.filter(is_active=True, is_staff=False, is_superuser=False)
    if request.method == "GET":
        return Response([
            {"id": u.pk, "usuario": u.username, "ficha": ficha_de(u)}
            for u in alumnos.select_related("perfil").order_by("username")
        ])
    if not isinstance(request.data.get("id"), int):
        raise ValidationError({"detail": "Selecciona un estudiante."})
    alumno = get_object_or_404(alumnos, pk=request.data["id"])
    datos = Ficha(data=request.data.get("ficha"))
    if not datos.is_valid():
        raise ValidationError({"detail": "Revisa los campos de la ficha y los códigos de los cursos.", "campos": datos.errors})
    try:
        with transaction.atomic():
            perfil, _ = PerfilAcademico.objects.update_or_create(usuario=alumno, defaults=datos.validated_data)
    except IntegrityError as error:
        raise ValidationError({"detail": "El código ya pertenece a otro estudiante."}) from error
    return Response(Ficha(perfil).data)
