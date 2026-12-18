import hashlib
import os
from io import BytesIO
from uuid import uuid4

from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.cache import never_cache
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics import renderPDF
from reportlab.graphics.shapes import Drawing
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import simpleSplit
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from modules.identidad.permisos import es_revisor
from modules.identidad.perfiles import MATRICULA
from ..models import ConstanciaEmitida
from .matricula import generar_matricula


def generar_pdf(titular, token, fecha):
    base = os.environ.get("RUTA_PUBLIC_URL", "http://localhost:15173").rstrip("/")
    salida = BytesIO()
    lienzo = Canvas(salida, pagesize=(595, 842))
    lienzo.setTitle("RUTA | Constancia de estudios de prueba")

    def linea(y, texto, tam=12, fuente="Helvetica", color="#153d35", x=54):
        lienzo.setFillColor(color)
        lienzo.setFont(fuente, tam)
        lienzo.drawString(x, y, texto)

    linea(764, "RUTA", 24, "Helvetica-Bold")
    linea(741, "TRÁMITES UNIVERSITARIOS", 10)
    lienzo.setStrokeColor("#16725d")
    lienzo.line(54, 721, 541, 721)
    linea(667, "Constancia de estudios", 34, "Times-Bold")
    linea(634, "DOCUMENTO DE PRUEBA  /  SIN VALIDEZ OFICIAL", 12, "Helvetica-Bold", "#98411c")
    linea(566, "Titular de la cuenta", 11)
    for i, parte in enumerate(simpleSplit(titular, "Helvetica-Bold", 16, 485)):
        linea(538 - i * 20, parte, 16, "Helvetica-Bold")
    linea(433, "Se deja constancia de la aprobación de la solicitud de constancia de")
    linea(413, "estudios en el entorno de prueba de RUTA. Este documento no acredita")
    linea(393, "matrícula ni sustituye una certificación emitida por la universidad.")
    linea(342, "Fecha de emisión: " + fecha.strftime("%d/%m/%Y"))
    linea(320, "Registro: " + str(token), 10)
    lienzo.line(54, 226, 541, 226)
    qr = Drawing(125, 125)
    qr.add(QrCodeWidget(f"{base}/?verificar={token}", barWidth=125, barHeight=125))
    renderPDF.draw(qr, lienzo, 44, 76)
    linea(155, "Comprobar el archivo", 14, "Helvetica-Bold", x=186)
    linea(131, "Escanea el QR y selecciona el PDF original en RUTA.", 11, x=186)
    linea(111, "La comparación se realiza en tu dispositivo.", 11, x=186)
    lienzo.save()
    return salida.getvalue()


def emitir(solicitud):
    token = uuid4()
    titular = solicitud.titular.get_full_name() or solicitud.titular.get_username()
    if solicitud.tramite.clave == MATRICULA:
        ficha = solicitud.historial.filter(ficha__isnull=False).latest("pk").ficha
        base = os.environ.get("RUTA_PUBLIC_URL", "http://localhost:15173").rstrip("/")
        contenido = generar_matricula(ficha, token, timezone.localdate(), base)
    else:
        contenido = generar_pdf(titular, token, timezone.localdate())
    ConstanciaEmitida.objects.create(
        solicitud=solicitud, token=token, pdf=contenido,
        sha256=hashlib.sha256(contenido).hexdigest(),
    )


@never_cache
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def descargar_constancia(request, codigo):
    consulta = ConstanciaEmitida.objects.filter(solicitud_id=codigo)
    if not es_revisor(request.user):
        consulta = consulta.filter(solicitud__titular=request.user)
    documento = get_object_or_404(consulta)
    respuesta = FileResponse(BytesIO(bytes(documento.pdf)), as_attachment=True,
                             filename=f"ruta-{documento.solicitud.tramite.clave.removesuffix('-demo')}.pdf", content_type="application/pdf")
    respuesta["Cache-Control"] = "private, no-store"
    return respuesta


@never_cache
@api_view(["GET"])
@permission_classes([AllowAny])
def verificar_constancia(request, token):
    documento = get_object_or_404(ConstanciaEmitida.objects.defer("pdf"), token=token)
    return Response({"fecha": timezone.localdate(documento.emitida_en), "sha256": documento.sha256})
