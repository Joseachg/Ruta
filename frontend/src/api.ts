export type Sesion = { usuario: string | null; csrf: string }
export type Tramite = {
  clave: string
  nombre: string
  indicaciones: string
  requisitos: string[]
  frases_orientacion: string[]
  demostracion: boolean
}
export type Adjunto = { id: string; nombre: string; descarga: string }
export type Evento = { estado: string; ocurrido_en: string; observacion: string; adjunto: Adjunto | null }
export type Solicitud = {
  codigo: string
  tramite: string
  motivo: string
  estado: string
  estado_codigo: string
  creada_en: string
  historial: Evento[]
}
export type Clasificacion = {
  resultado: 'sugerencia' | 'aclaracion' | 'fuera_del_catalogo'
  tramite: Pick<Tramite, 'clave' | 'nombre'> | null
  mensaje: string
}
export type Orientacion = {
  resultado: 'orientacion' | 'sin_evidencia'
  respuesta: string
  fuentes: { titulo: string; url: string; ubicacion: string }[]
}

const base = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/+$/, '')

async function consultar<T>(ruta: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(ruta.startsWith('/api/') ? base + ruta : ruta, {
    credentials: 'same-origin',
    ...options,
  })
  const datos = await response.json().catch(() => null)
  if (!response.ok) {
    const mensaje = datos?.detail ?? datos?.error ?? datos?.adjunto?.[0] ?? datos?.motivo?.[0]
    throw new Error(typeof mensaje === 'string' ? mensaje : 'No pudimos completar la operación.')
  }
  if (datos === null) throw new Error('La API no devolvió una respuesta válida.')
  return datos as T
}

function enviar<T>(ruta: string, cuerpo: object | FormData, csrf?: string) {
  const esFormulario = cuerpo instanceof FormData
  const headers = new Headers()
  if (!esFormulario) headers.set('Content-Type', 'application/json')
  if (csrf) headers.set('X-CSRFToken', csrf)
  return consultar<T>(ruta, {
    method: 'POST', headers, body: esFormulario ? cuerpo : JSON.stringify(cuerpo),
  })
}

export const obtenerSesion = () => consultar<Sesion>('/api/sesion/')
export const iniciarSesion = (csrf: string, usuario: string, clave: string) =>
  enviar<Sesion>('/api/sesion/', { usuario, clave }, csrf)
export const cerrarSesion = (csrf: string) => enviar<Sesion>('/api/sesion/cerrar/', {}, csrf)
export const obtenerCatalogo = () => consultar<Tramite[]>('/api/catalogo/')
export const obtenerSolicitudes = () => consultar<Solicitud[]>('/api/solicitudes/')
export const enviarSolicitud = (csrf: string, tramite: string, motivo: string, intento: string, adjunto: File) => {
  const datos = new FormData()
  datos.set('tramite', tramite)
  datos.set('motivo', motivo)
  datos.set('intento', intento)
  datos.set('adjunto', adjunto)
  return enviar<Solicitud>('/api/solicitudes/', datos, csrf)
}

const rutaSolicitud = (codigo: string) => '/api/solicitudes/' + encodeURIComponent(codigo) + '/'
export const obtenerSolicitud = (codigo: string) => consultar<Solicitud>(rutaSolicitud(codigo))
export const subsanarSolicitud = (csrf: string, codigo: string, intento: string, adjunto: File) => {
  const datos = new FormData()
  datos.set('intento', intento)
  datos.set('adjunto', adjunto)
  return enviar<Solicitud>(rutaSolicitud(codigo) + 'subsanar/', datos, csrf)
}

export const descargarAdjunto = (adjunto: Adjunto) => base + adjunto.descarga
export const clasificar = (descripcion: string, catalogo: Tramite[]) =>
  enviar<Clasificacion>('/asistencia/clasificar', {
    descripcion,
    catalogo: catalogo.map(({ clave, nombre, frases_orientacion }) => ({ clave, nombre, frases_orientacion })),
  })
export const orientar = (tramite: string, pregunta: string) =>
  enviar<Orientacion>('/asistencia/orientar', { tramite, pregunta })

export function errorDePdf(archivo: File) {
  if (!archivo.name.toLowerCase().endsWith('.pdf') || archivo.size === 0 || archivo.size > 5 * 1024 * 1024) {
    return 'Selecciona un PDF de hasta 5 MB.'
  }
  return ''
}

export const mensajeDeError = (error: unknown) =>
  error instanceof TypeError ? 'No se pudo conectar con RUTA. Inténtalo de nuevo.'
  : error instanceof Error ? error.message : 'Ocurrió un error. Inténtalo de nuevo.'
