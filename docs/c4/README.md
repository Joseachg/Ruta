# Diagramas C4 de RUTA

RUTA es el sistema de trámites universitarios. Las vistas **Contexto**, **Contenedores**, **Componentes** y **Despliegue local** describen lo implementado. La última vista documenta la topología **prevista** para la demo pública. La decisión que explica esta estructura está en el [ADR-0001](../adr/ADR-0001.md).

Las flechas continuas muestran el flujo principal. Las discontinuas indican operaciones opcionales o una referencia documental.

## 1. Contexto del sistema

El estudiante prepara, envía y sigue su solicitud. El revisor consulta el expediente, solicita correcciones y registra una decisión. GroqCloud aporta inferencia. El TUPA de la UNAMBA se representa como fuente documental pública cuya información verificada se mantiene en fichas versionadas y cuyos enlaces se muestran en la orientación.

```mermaid
flowchart TB
    estudiante(["Estudiante<br/>Persona"])
    revisor(["Revisor autorizado<br/>Persona"])
    ruta["RUTA<br/>Sistema de trámites universitarios"]
    groq["GroqCloud<br/>Sistema externo de inferencia"]
    tupa["TUPA de la UNAMBA<br/>Fuente documental pública"]

    estudiante -->|"Envía, subsana y consulta solicitudes"| ruta
    revisor -->|"Revisa PDF y registra decisiones"| ruta
    ruta -.->|"Clasificación y análisis de texto · HTTPS"| groq
    ruta -.->|"Cita de las fichas verificadas"| tupa

    classDef persona fill:#e6eff6,stroke:#365972,color:#153048
    classDef interno fill:#244d44,stroke:#18392f,color:#ffffff
    classDef externo fill:#f2f1ec,stroke:#73766d,color:#20241f
    class estudiante,revisor persona
    class ruta interno
    class groq,tupa externo
```

## 2. Contenedores

La web incluye el portal de estudiante, la bandeja de revisión y el visor PDF. Trámites autentica a los usuarios y aplica las reglas del expediente. Asistencia ejecuta las operaciones opcionales. Las fichas de orientación se distribuyen junto con Asistencia. Los archivos PDF se acceden siempre a través de Trámites.

```mermaid
flowchart TB
    estudiante(["Estudiante"])
    revisor(["Revisor autorizado"])

    subgraph ruta["RUTA · Límite del sistema"]
      web["Web RUTA<br/>React, TypeScript y PDF.js"]
      tramites["Trámites<br/>Django y DRF"]
      asistencia["Asistencia<br/>Python y pypdf"]
      db[("Base de RUTA<br/>PostgreSQL")]
      pdf[("Almacén privado<br/>Archivos o API S3")]

      web -->|"Sesiones y expedientes · /api/"| tramites
      web -.->|"Asistencia del estudiante · /asistencia/"| asistencia
      tramites -.->|"Análisis a petición del revisor · /analizar"| asistencia
      tramites -->|"Datos e historial · ORM"| db
      tramites -->|"Versiones PDF · Django Storage"| pdf
    end

    groq["GroqCloud<br/>Sistema externo"]
    estudiante -->|"Envío y seguimiento"| web
    revisor -->|"Expedientes y decisiones"| web
    asistencia -.->|"Descripción o texto extraído · HTTPS"| groq

    classDef interno fill:#e9f1ed,stroke:#386251,color:#16392e
    classDef datos fill:#f8f0dc,stroke:#78623b,color:#3e3019
    classDef externo fill:#f2f1ec,stroke:#73766d,color:#20241f
    class web,tramites,asistencia interno
    class db,pdf datos
    class groq,estudiante,revisor externo
```

## 3. Componentes de Trámites

El diagrama amplía el servicio que se encarga de los expedientes. La aplicación de Solicitudes define `RepositorioSolicitudes`. Su adaptador Django implementa ese contrato y aplica la regla de transición dentro de la transacción que guarda el estado y el evento. La integración de análisis usa un adaptador del módulo Documentos.

```mermaid
flowchart TB
    web["Web RUTA · React"]

    subgraph tramites["Trámites · Límite del contenedor Django"]
      drf["API de expedientes<br/>Adaptador DRF"]
      admin["Django Admin<br/>Adaptador administrativo"]
      identidad["Identidad<br/>Sesiones y permisos Django"]
      catalogo["Catálogo<br/>Trámites habilitados"]
      casos["Aplicación de Solicitudes<br/>Casos de uso y contrato del repositorio"]
      dominio["Dominio de Solicitudes<br/>Estados y transiciones"]
      repo["SolicitudesDjango<br/>Adaptador de persistencia"]
      documentos["Documentos<br/>PDF privados y recibos de IA"]

      drf -->|"Invoca"| casos
      admin -->|"Invoca"| casos
      drf -->|"Aplica permisos"| identidad
      casos -->|"Usa el contrato"| repo
      repo -->|"Valida transición"| dominio
      drf -->|"Lee o analiza PDF"| documentos
    end

    db[("PostgreSQL")]
    pdf[("Almacén privado de PDF")]
    asistencia["Asistencia · Python"]

    web -->|"Expedientes y revisión"| drf
    web -->|"Sesión"| identidad
    web -->|"Catálogo"| catalogo
    repo -->|"Guarda estado e historial"| db
    repo -->|"Guarda versiones"| pdf
    documentos -->|"Lee archivos autorizados"| pdf
    documentos -.->|"Pide análisis · HTTP"| asistencia

    classDef componente fill:#e9f1ed,stroke:#386251,color:#16392e
    classDef nucleo fill:#244d44,stroke:#18392f,color:#ffffff
    classDef entorno fill:#f2f1ec,stroke:#73766d,color:#20241f
    class drf,admin,identidad,catalogo,repo,documentos componente
    class casos,dominio nucleo
    class web,db,pdf,asistencia entorno
```

## 4. Despliegue local verificado

Docker Compose levanta cuatro servicios. Docker persiste los datos y los adjuntos en volúmenes independientes. Vite actúa como proxy de las dos API para la web. GroqCloud se usa cuando el entorno tiene configurado ese proveedor.

```mermaid
flowchart TB
    subgraph pc["Equipo de desarrollo · Windows"]
      web["Navegador<br/>Instancia de Web RUTA"]
      subgraph compose["Proyecto ruta · Docker Compose"]
        vite["frontend · Vite"]
        tramites["tramites · Gunicorn y Django"]
        asistencia["asistencia · Python WSGI"]
        postgres[("postgres · PostgreSQL<br/>Volumen postgres_data")]
        adjuntos[("Volumen adjuntos_privados<br/>Montado en Trámites")]

        vite -->|"API · :8000"| tramites
        vite -.->|"Asistencia · :8001"| asistencia
        tramites -.->|"Análisis · :8001"| asistencia
        tramites -->|"TCP · :5432"| postgres
        tramites -->|"Sistema de archivos"| adjuntos
      end
      web -->|"HTTP · localhost:15173"| vite
    end

    groq["GroqCloud · Proveedor externo"]
    asistencia -.->|"Inferencia si está configurada · HTTPS"| groq
    classDef instancia fill:#e9f1ed,stroke:#386251,color:#16392e
    classDef datos fill:#f8f0dc,stroke:#78623b,color:#3e3019
    class web,vite,tramites,asistencia,groq instancia
    class postgres,adjuntos datos
```

El puerto web predeterminado se configura con `RUTA_WEB_PORT`. Las definiciones de los servicios, el montaje y las variables están en [compose.yaml](../../compose.yaml).

## 5. Despliegue previsto para la demo pública

El repositorio contiene el Blueprint de Render y las funciones de Cloudflare Pages. Esta vista representa el destino de esos archivos de configuración. La prueba desde otra red y la habilitación de las cuentas siguen pendientes.

```mermaid
flowchart TB
    web["Navegador<br/>Instancia de Web RUTA"]
    subgraph cf["Cloudflare Pages"]
      pages["Sitio y proxy<br/>Pages y Pages Functions"]
    end
    subgraph render["Render · Servicios Docker"]
      tramites["ruta-tramites<br/>Gunicorn y Django"]
      asistencia["ruta-asistencia<br/>Python WSGI"]
      tramites -.->|"Análisis con token de servicio · HTTPS"| asistencia
    end
    subgraph supa["Supabase"]
      db[("Base de RUTA<br/>PostgreSQL")]
      pdf[("Bucket privado<br/>Supabase Storage")]
    end
    groq["GroqCloud · Proveedor externo"]

    web -->|"SPA y rutas del mismo origen · HTTPS"| pages
    pages -->|"API y verificación de sesión · HTTPS"| tramites
    pages -.->|"Asistencia con token de servicio · HTTPS"| asistencia
    tramites -->|"PostgreSQL sobre TLS"| db
    tramites -->|"API S3 sobre HTTPS"| pdf
    asistencia -.->|"Inferencia · HTTPS"| groq

    classDef instancia fill:#e9f1ed,stroke:#386251,color:#16392e
    classDef datos fill:#f8f0dc,stroke:#78623b,color:#3e3019
    class web,pages,tramites,asistencia,groq instancia
    class db,pdf datos
```

[Blueprint de Render](../../render.yaml) · [Guía de publicación](../infra/DEMO_PUBLICA.md)

**Entrega académica.** El plan propone evaluar una operación propia de clasificación en AWS Lambda y registrar resultado y duración en CloudWatch. Se incorporará su vista de despliegue cuando se confirme el alcance y exista evidencia del entorno. [Requisitos del curso](../RUTA_PLAN_PROYECTO.md#6-entrega-del-curso-y-evidencias)
