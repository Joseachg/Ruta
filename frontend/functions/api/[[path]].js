import { destino, errorJson, respuestaPrivada } from '../_ruta.js'

const encabezados = ['Accept', 'Content-Type', 'Cookie', 'Origin', 'Referer', 'X-CSRFToken']

export async function onRequest({ request, env }) {
  const publicada = new URL(request.url)
  if (!publicada.pathname.startsWith('/api/')) return errorJson(404, 'Ruta no encontrada.')
  if (!['GET', 'HEAD', 'POST'].includes(request.method)) {
    return errorJson(405, 'Método no permitido.')
  }
  if (!env.RUTA_TRAMITES_URL) return errorJson(503, 'Trámites no está configurado.')

  const headers = new Headers()
  for (const nombre of encabezados) {
    const valor = request.headers.get(nombre)
    if (valor !== null) headers.set(nombre, valor)
  }

  try {
    const url = destino(env.RUTA_TRAMITES_URL, publicada.pathname + publicada.search)
    const upstream = await fetch(url, {
      method: request.method,
      headers,
      body: request.method === 'POST' ? request.body : undefined,
      redirect: 'manual',
    })
    return respuestaPrivada(upstream)
  } catch {
    return errorJson(503, 'Trámites no está disponible.')
  }
}
