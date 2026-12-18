from io import BytesIO

from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.pdfgen.canvas import Canvas


def generar_matricula(ficha, token, fecha, base):
    salida = BytesIO()
    pdf = Canvas(salida, pagesize=(842, 595))
    pdf.setTitle("RUTA | Constancia de matrícula")
    cursos = ficha["cursos"]
    total = sum(curso["creditos"] for curso in cursos)
    tinta = "#143e37"

    def texto(x, y, valor, ancho, tam=11, negrita=False):
        fuente = "Helvetica-Bold" if negrita else "Helvetica"
        tam = min(tam, tam * ancho / max(1, pdf.stringWidth(str(valor), fuente, tam)))
        pdf.setFont(fuente, tam)
        pdf.drawString(x, y, str(valor))

    for inicio in range(0, len(cursos), 10):
        pdf.setFillColor(tinta)
        texto(42, 550, "RUTA", 90, 22, True)
        pdf.setFont("Helvetica", 10)
        pdf.drawCentredString(421, 557, "SERVICIOS ACADÉMICOS   /   PORTAL UNIVERSITARIO")
        pdf.setFont("Helvetica-Bold", 19)
        pdf.drawCentredString(421, 530, "CONSTANCIA DE MATRÍCULA")
        texto(707, 548, fecha.strftime("%d/%m/%Y"), 90)
        pdf.setStrokeColor(tinta)
        pdf.line(42, 511, 800, 511)
        for y, izq, valor, der, dato in [
            (485, "Carrera profesional", ficha["carrera"], "Semestre", ficha["semestre"]),
            (462, "Apellidos y nombres", ficha["nombres"], "Código", ficha["codigo"]),
        ]:
            texto(42, y, izq, 112)
            texto(162, y, valor, 414, 12, True)
            texto(601, y, der, 65)
            texto(679, y, dato, 120, 12, True)
        columnas = [(50, 27), (85, 110), (206, 389), (610, 94), (731, 65)]
        pdf.rect(42, 417, 758, 26, fill=1, stroke=0)
        pdf.setFillColor("#ffffff")
        for (x, ancho), nombre in zip(columnas, ["N.º", "Código", "Asignatura", "Categoría", "Créditos"]):
            texto(x, 427, nombre, ancho, 11, True)
        y = 398
        for indice, curso in enumerate(cursos[inicio:inicio + 10], inicio + 1):
            pdf.setFillColor("#172d2a")
            fila = [indice, curso["codigo"], curso["nombre"], curso["categoria"], curso["creditos"]]
            for (x, ancho), dato in zip(columnas, fila):
                texto(x, y, dato, ancho)
            pdf.setStrokeColor("#d3dfd9")
            pdf.line(42, y - 7, 800, y - 7)
            y -= 23
        pdf.setFillColor(tinta)
        if inicio + 10 >= len(cursos):
            texto(598, y - 6, "Total de créditos", 118, 12, True)
            texto(731, y - 6, total, 55, 12, True)
        pdf.line(42, 129, 800, 129)
        pdf.setFillColor("#893e16")
        texto(42, 97, "DOCUMENTO DE PRUEBA · SIN VALIDEZ OFICIAL PARA TRÁMITES ADMINISTRATIVOS", 580, 11, True)
        pdf.setFillColor(tinta)
        texto(42, 72, f"Registro RUTA   {token}", 425, 10)
        texto(42, 47, f"Página {inicio // 10 + 1} de {(len(cursos) + 9) // 10}", 180, 10)
        texto(555, 61, "Verificar este PDF", 132, 11)
        qr = Drawing(102, 102)
        qr.add(QrCodeWidget(f"{base}/?verificar={token}", barWidth=102, barHeight=102))
        renderPDF.draw(qr, pdf, 699, 20)
        pdf.showPage()
    pdf.save()
    return salida.getvalue()
