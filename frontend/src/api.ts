export type Rol = 'estudiante' | 'revisor'
export type Sesion = { usuario: string | null; csrf: string }
export type Condiciones = { tarifa: string; plazo: number; codigo_pago: string }
export type Comparacion = {
  campos: Record<string, { valor: string; pagina: number }>
  avisos: string[]; esperado: string; codigo: string
}
export type Tramite = Condiciones & {
  clave: string
  nombre: string
  indicaciones: string
  requisitos: string[]
  frases_orientacion: string[]
  demostracion: boolean
}
export type Adjunto = { pago?: Comparacion | null; id: string; nombre: string; descarga: string; analisis: { analisis: Analisis; fecha_unix: number; sha256: string } | null }
export type Evento = { ficha: Ficha | null; estado: string; ocurrido_en: string; observacion: string; adjunto: Adjunto | null }
export type Solicitud = {
  creditos: number | null
  constancia: Adjunto | null
  codigo: string
  tramite: string
  tramite_clave: string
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
export type Analisis = {
  recibo?: string
  modelo?: string
  resultado: string
  mensaje: string
  hallazgos: { requisito: string; estado: string; evidencia: string; observacion: string; pagina?: number }[]
  fuentes: { titulo: string; url: string }[]
}

export async function analizarPDF(archivo: File, tramite: string, signal?: AbortSignal): Promise<Analisis> {
  const codificado = await new Promise<string>((resolve, reject) => {
    const lector = new FileReader()
    lector.onload = () => resolve(String(lector.result).split(',')[1])
    lector.onerror = () => reject(new Error('No se pudo leer el archivo.'))
    lector.readAsDataURL(archivo)
  })
  return enviar<Analisis>('/asistencia/analizar', { tramite, pdf_base64: codificado }, undefined, signal)
}

const base = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/+$/, '')

async function consultar<T>(ruta: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(ruta.startsWith('/api/') ? base + ruta : ruta, {
    credentials: 'same-origin',
    ...options,
  })
  if (ruta.startsWith('/api/verificar/') && response.status === 404) {
    throw new Error('Este código no corresponde a una constancia registrada en RUTA.')
  }
  const datos = await response.json().catch(() => null)
  if (!response.ok) {
    const mensaje = datos?.detail ?? datos?.error ?? datos?.analisis_recibo?.[0] ?? datos?.adjunto?.[0] ?? datos?.motivo?.[0]
    throw new Error(typeof mensaje === 'string' ? mensaje : 'No pudimos completar la operación.')
  }
  if (datos === null) throw new Error('La API no devolvió una respuesta válida.')
  return datos as T
}

function enviar<T>(ruta: string, cuerpo: object | FormData, csrf?: string, signal?: AbortSignal) {
  const esFormulario = cuerpo instanceof FormData
  const headers = new Headers()
  if (!esFormulario) headers.set('Content-Type', 'application/json')
  if (csrf) headers.set('X-CSRFToken', csrf)
  return consultar<T>(ruta, {
    method: 'POST', headers, signal, body: esFormulario ? cuerpo : JSON.stringify(cuerpo),
  })
}

export function verificarRegistro(token: string) {
  if (!/^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/i.test(token)) {
    return Promise.reject(new Error('El código de verificación no es válido.'))
  }
  return consultar<{ fecha: string; sha256: string }>('/api/verificar/' + token + '/')
}

const rutaSesion = (rol: Rol) => rol === 'revisor' ? '/api/revision/sesion/' : '/api/sesion/'
export const obtenerSesion = (rol: Rol = 'estudiante') => consultar<Sesion>(rutaSesion(rol))
export const iniciarSesion = (csrf: string, usuario: string, clave: string, rol: Rol) =>
  enviar<Sesion>(rutaSesion(rol), { usuario, clave }, csrf)
export const cerrarSesion = (csrf: string, rol: Rol) => enviar<Sesion>(rutaSesion(rol) + 'cerrar/', {}, csrf)

export type ResumenRevision = Pick<Solicitud, 'codigo' | 'tramite' | 'estado' | 'estado_codigo' | 'creada_en'> & { titular: string }
export type ExpedienteRevision = Solicitud & { titular: string }
export type AccionRevision = 'iniciar' | 'observar' | 'aprobar'
export type Bandeja = { count: number; next: string | null; previous: string | null; results: ResumenRevision[]; puede_revisar: boolean }
const rutaRevision = '/api/revision/solicitudes/'
const rutaExpediente = (codigo: string) => rutaRevision + encodeURIComponent(codigo) + '/'
export const obtenerBandeja = (pagina: number, estado: string, q: string, tramite = '') =>
  consultar<Bandeja>(rutaRevision + '?' + new URLSearchParams({ page: String(pagina), estado, q, tramite }))
export const obtenerExpediente = (codigo: string) => consultar<ExpedienteRevision>(rutaExpediente(codigo))
export const resolverExpediente = (csrf: string, codigo: string, accion: AccionRevision, observacion: string) =>
  enviar<ExpedienteRevision>(rutaExpediente(codigo), { accion, observacion }, csrf)
export const analizarExpediente = (csrf: string, codigo: string, adjunto: string) =>
  enviar<ExpedienteRevision>(rutaExpediente(codigo) + 'adjuntos/' + encodeURIComponent(adjunto) + '/analizar/', {}, csrf)
export const obtenerCatalogo = () => consultar<Tramite[]>('/api/catalogo/')
export const obtenerSolicitudes = (offset = 0) => consultar<Solicitud[]>('/api/solicitudes/?offset=' + offset + '&limite=51')
export const enviarSolicitud = (csrf: string, tramite: string, motivo: string, intento: string, adjunto: File, recibo = '', creditos?: number) => {
  const datos = new FormData()
  if (creditos) datos.set('creditos', String(creditos))
  datos.set('tramite', tramite)
  datos.set('motivo', motivo)
  datos.set('intento', intento)
  if (adjunto) datos.set('adjunto', adjunto)
  if (recibo) datos.set('analisis_recibo', recibo)
  return enviar<Solicitud>('/api/solicitudes/', datos, csrf)
}

const rutaSolicitud = (codigo: string) => '/api/solicitudes/' + encodeURIComponent(codigo) + '/'
export const obtenerSolicitud = (codigo: string) => consultar<Solicitud>(rutaSolicitud(codigo))
export const subsanarSolicitud = (csrf: string, codigo: string, intento: string, adjunto: File | undefined, recibo = '') => {
  const datos = new FormData()
  datos.set('intento', intento)
  if (adjunto) datos.set('adjunto', adjunto)
  if (recibo) datos.set('analisis_recibo', recibo)
  return enviar<Solicitud>(rutaSolicitud(codigo) + 'subsanar/', datos, csrf)
}

export const descargarAdjunto = (adjunto: Adjunto) => base + adjunto.descarga
export const clasificar = (descripcion: string, catalogo: Tramite[], signal?: AbortSignal) =>
  enviar<Clasificacion>('/asistencia/clasificar', {
    descripcion,
    catalogo: catalogo.map(({ clave, nombre, frases_orientacion }) => ({ clave, nombre, frases_orientacion })),
  }, undefined, signal)
export function errorDePdf(archivo: File) {
  if (!archivo.name.toLowerCase().endsWith('.pdf') || archivo.size === 0 || archivo.size > 5 * 1024 * 1024) {
    return 'Selecciona un PDF de hasta 5 MB.'
  }
  return ''
}

export async function revisarEstructuraPdf(archivo: File) {
  const error = errorDePdf(archivo)
  if (error) return error
  const [inicio, final] = await Promise.all([archivo.slice(0, 12).text(), archivo.slice(-2048).text()])
  if (!/^%PDF-[12]\.\d\b/.test(inicio)) return 'El archivo no tiene un encabezado PDF válido.'
  if (!final.replace(/[\0\t\n\r \f]+$/, '').endsWith('%%EOF')) return 'El PDF parece incompleto.'
  return ''
}

export const mensajeDeError = (error: unknown) =>
  error instanceof TypeError ? 'No se pudo conectar con RUTA. Inténtalo de nuevo.'
  : error instanceof Error ? error.message : 'Ocurrió un error. Inténtalo de nuevo.'

export const MATRICULA = 'constancia-matricula'
export const ESTUDIOS = 'constancia-de-estudios-demo'
export type Curso = { codigo: string; nombre: string; categoria: string; creditos: number }
export type Ficha = { nombres: string; codigo: string; carrera: string; semestre: string; cursos: Curso[] }
export type Alumno = { id: number; usuario: string; ficha: Ficha | null }
export type TipoGestion = Condiciones & Pick<Tramite, 'clave' | 'nombre' | 'indicaciones' | 'requisitos'> & { activo: boolean }
export type Aviso = { id: number; codigo: string; tramite: string; fecha: string; leido: boolean; estado: string }
export type PortalDatos = { avisos: Aviso[]; totales: Record<string, number>; perfiles: boolean; catalogo: boolean }
export const obtenerPortal = () => consultar<PortalDatos>('/api/portal/')
export const leerAviso = (csrf: string, evento: number | 'todos') => enviar<PortalDatos>('/api/portal/', { evento }, csrf)
export const obtenerFicha = () => consultar<{ ficha: Ficha | null }>('/api/perfil/')
export const obtenerAlumnos = () => consultar<Alumno[]>('/api/revision/estudiantes/')
export const guardarFicha = (csrf: string, id: number, ficha: Ficha) =>
  enviar<Ficha>('/api/revision/estudiantes/', { id, ficha }, csrf)
export const listarTipos = () => consultar<TipoGestion[]>('/api/revision/catalogo/')
export const guardarTipo = (csrf: string, tipo: TipoGestion) =>
  enviar<TipoGestion[]>('/api/revision/catalogo/', tipo, csrf)

export const CONVALIDACION = 'convalidacion-de-cursos-demo'
export function compararPago(csrf: string, tramite: string, archivo: File, signal: AbortSignal, creditos?: number) {
  const datos = new FormData()
  datos.set('adjunto', archivo)
  datos.set('tramite', tramite)
  if (creditos) datos.set('creditos', String(creditos))
  return enviar<Comparacion>('/api/comparar-pago/', datos, csrf, signal)
}
export type Guia = { respuesta: string; tema: string; resultado: string; fuentes: {titulo: string; url: string}[] }
export const consultarGuia = (tramite: string, pregunta: string) =>
  enviar<Guia>('/asistencia/orientar', { tramite, pregunta })
