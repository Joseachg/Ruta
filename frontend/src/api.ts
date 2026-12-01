export type Sesion = { usuario: string | null; csrf: string }
export type Tramite = { clave: string; nombre: string; indicaciones: string }
export type Evento = { estado: string; ocurrido_en: string }
export type Solicitud = {
  codigo: string
  tramite: string
  motivo: string
  estado: string
  creada_en: string
  historial: Evento[]
}

const base = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/+$/, '')

async function consultar<T>(ruta: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(base + ruta, {
    credentials: 'same-origin',
    ...options,
  })
  const datos = await response.json().catch(() => null)
  if (!response.ok) {
    const mensaje = datos?.detail ?? datos?.motivo?.[0]
    throw new Error(typeof mensaje === 'string' ? mensaje : 'No pudimos completar la operación.')
  }
  if (datos === null) throw new Error('La API no devolvió una respuesta válida.')
  return datos as T
}

function enviar<T>(ruta: string, csrf: string, cuerpo: object) {
  return consultar<T>(ruta, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf },
    body: JSON.stringify(cuerpo),
  })
}

export const obtenerSesion = () => consultar<Sesion>('/api/sesion/')
export const iniciarSesion = (csrf: string, usuario: string, clave: string) =>
  enviar<Sesion>('/api/sesion/', csrf, { usuario, clave })
export const cerrarSesion = (csrf: string) => enviar<Sesion>('/api/sesion/cerrar/', csrf, {})
export const obtenerCatalogo = () => consultar<Tramite[]>('/api/catalogo/')
export const obtenerSolicitudes = () => consultar<Solicitud[]>('/api/solicitudes/')
export const enviarSolicitud = (csrf: string, tramite: string, motivo: string, intento: string) =>
  enviar<Solicitud>('/api/solicitudes/', csrf, { tramite, motivo, intento })
export const obtenerSolicitud = (codigo: string) =>
  consultar<Solicitud>('/api/solicitudes/' + encodeURIComponent(codigo) + '/')

export const mensajeDeError = (error: unknown) =>
  error instanceof TypeError ? 'No se pudo conectar con RUTA. Inténtalo de nuevo.'
  : error instanceof Error ? error.message : 'Ocurrió un error. Inténtalo de nuevo.'
