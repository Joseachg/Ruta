import { destino, errorJson, respuestaPrivada } from '../_ruta.js'

const rutas = new Map([
  ['/asistencia/clasificar', '/clasificar'],
  ['/asistencia/orientar', '/orientar'],
  ['/asistencia/analizar', '/analizar'],
])

export async function onRequest({ request, env }) {
  if (request.method !== 'POST') return errorJson(405, 'Método no permitido.')
  const publicada = new URL(request.url)
  const ruta = rutas.get(publicada.pathname)
  if (!ruta) return errorJson(404, 'Ruta no encontrada.')
  if (request.headers.get('Origin') !== publicada.origin) return errorJson(403, 'El origen de la consulta no está permitido.')

  const cookie = request.headers.get('Cookie')
  if (!cookie) return errorJson(401, 'Inicia sesión para usar Asistencia.')
  if (!env.RUTA_TRAMITES_URL || !env.RUTA_ASISTENCIA_URL || !env.RUTA_ASISTENCIA_TOKEN) {
    return errorJson(503, 'Asistencia no está configurada.')
  }

  try {
    const sesion = await fetch(destino(env.RUTA_TRAMITES_URL, '/api/sesion/'), {
      headers: { Cookie: cookie, Accept: 'application/json' },
      redirect: 'manual',
    })
    if (!sesion.ok) return errorJson(503, 'No se pudo comprobar la sesión.')
    if (!(await sesion.json()).usuario) return errorJson(401, 'Inicia sesión para usar Asistencia.')

    const upstream = await fetch(destino(env.RUTA_ASISTENCIA_URL, ruta), {
      method: 'POST',
      headers: {
        'Content-Type': request.headers.get('Content-Type') || 'application/json',
        'X-RUTA-Asistencia-Token': env.RUTA_ASISTENCIA_TOKEN,
      },
      body: request.body,
      redirect: 'manual',
    })
    return respuestaPrivada(upstream)
  } catch {
    return errorJson(503, 'Asistencia no está disponible.')
  }
}
