# DEVLOG

## 1 de diciembre de 2026

Se guardó el esqueleto en el commit `fb2d361`. Se implementó la constancia de estudios ficticia con inicio de sesión, confirmación de envío, código de seguimiento y revisión desde Django Admin. El estado y su historial se guardan en la misma transacción. Los adjuntos y las observaciones quedan para el siguiente flujo.

Se ejecutaron seis pruebas de integración en PostgreSQL y se compiló React. En Chrome se validó el recorrido desde una sesión de estudiante en una pantalla de 390 píxeles hasta el historial de una solicitud aprobada en una sesión revisora. Asistencia estuvo detenida durante el recorrido.

## 26 de noviembre de 2026

Se creó la estructura de React, Trámites y Asistencia. El primer punto de integración es la consulta de salud de Trámites desde React. Los casos de uso del dominio se incorporarán a partir del primer trámite.

Verificación local: React compiló y Vite pudo consultar la API de Django. Django aplicó sus migraciones en un PostgreSQL temporal y mostró el acceso al administrador. Trámites siguió respondiendo al detener Asistencia. Se validó la configuración de Compose. La prueba del conjunto de contenedores queda registrada cuando termine el arranque completo.
