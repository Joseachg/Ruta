export function errorJson(status, detail) {
  return Response.json({ detail }, { status, headers: { 'Cache-Control': 'private, no-store' } })
}

export function destino(base, ruta) {
  const origen = new URL(base)
  if (origen.protocol !== 'https:') throw new Error('El origen de la API debe usar HTTPS')
  const url = new URL(ruta, origen.origin)
  if (url.origin !== origen.origin) throw new Error('El destino debe permanecer en el mismo origen')
  return url
}

export function respuestaPrivada(upstream) {
  const respuesta = new Response(upstream.body, upstream)
  respuesta.headers.set('Cache-Control', 'private, no-store')
  return respuesta
}
