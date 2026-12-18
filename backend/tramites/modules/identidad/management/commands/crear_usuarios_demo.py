import os

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = "Crea cuentas ficticias de estudiante y revisor para un entorno de demostración."

    @transaction.atomic
    def handle(self, *args, **options):
        cuentas = [
            ("estudiante-demo", os.getenv("RUTA_DEMO_ESTUDIANTE_CLAVE", ""), False),
            ("revisor-demo", os.getenv("RUTA_DEMO_REVISOR_CLAVE", ""), True),
        ]
        if any(len(clave) < 14 for _, clave, _ in cuentas) or cuentas[0][1] == cuentas[1][1]:
            raise CommandError("Configura dos contraseñas distintas de al menos 14 caracteres.")

        modelo = get_user_model()
        permiso = Permission.objects.get(
            content_type__app_label="solicitudes", codename="change_solicitud"
        )
        for nombre, clave, es_revisor in cuentas:
            cuenta = modelo.objects.filter(username=nombre).first()
            if cuenta is not None:
                if cuenta.is_superuser or cuenta.is_staff != es_revisor or not cuenta.is_active:
                    raise CommandError(f"La cuenta {nombre} ya existe con otro rol o estado.")
                if not cuenta.check_password(clave):
                    raise CommandError(f"La cuenta {nombre} ya existe con otra contraseña.")
                if es_revisor and not cuenta.has_perm("solicitudes.change_solicitud"):
                    raise CommandError("La cuenta revisora no tiene el permiso de revisión.")
                continue

            cuenta = modelo.objects.create_user(username=nombre, password=clave, is_staff=es_revisor)
            if es_revisor:
                cuenta.user_permissions.add(permiso)
        call_command("preparar_portal")
        self.stdout.write(self.style.SUCCESS("Cuentas de demostración listas."))
