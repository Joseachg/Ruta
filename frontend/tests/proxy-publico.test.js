import assert from 'node:assert/strict'
import test from 'node:test'
import { onRequest as api } from '../functions/api/[[path]].js'
import { onRequest as asistencia } from '../functions/asistencia/[[path]].js'

const env = {
  RUTA_TRAMITES_URL: 'https://tramites.example',
  RUTA_ASISTENCIA_URL: 'https://asistencia.example',
  RUTA_ASISTENCIA_TOKEN: 'token-de-prueba',
}

function ejemploAsistencia(origin = 'https://ruta.example', cookie = 'sessionid=una-sesion') {
  return new Request('https://ruta.example/asistencia/clasificar', {
    method: 'POST',
    headers: { Origin: origin, Cookie: cookie, 'Content-Type': 'application/json' },
    body: JSON.stringify({ descripcion: 'constancia' }),
  })
}

test('el proxy mantiene cookies de sesión y evita cachear descargas', async (t) => {
  const fetchMock = t.mock.method(globalThis, 'fetch', async (_url, opciones) => {
    assert.equal(opciones.headers.get('Cookie'), 'sessionid=una-sesion')
    return new Response('PDF', {
      headers: [
        ['Content-Disposition', 'attachment; filename="constancia.pdf"'],
        ['Set-Cookie', 'csrftoken=uno; Secure'],
        ['Set-Cookie', 'sessionid=dos; Secure; HttpOnly'],
      ],
    })
  })
  const salida = await api({
    request: new Request('https://ruta.example/api/solicitudes/adjunto/', { headers: { Cookie: 'sessionid=una-sesion' } }),
    env,
  })
  assert.equal(fetchMock.mock.calls[0].arguments[0].href, 'https://tramites.example/api/solicitudes/adjunto/')
  assert.equal(salida.headers.getSetCookie().length, 2)
  assert.match(salida.headers.get('Content-Disposition'), /attachment/)
  assert.equal(salida.headers.get('Cache-Control'), 'private, no-store')
})

test('el proxy reenvía el cuerpo multipart con su delimitador y el token CSRF', async (t) => {
  t.mock.method(globalThis, 'fetch', async (_url, opciones) => {
    assert.equal(opciones.method, 'POST')
    assert.match(opciones.headers.get('Content-Type'), /multipart\/form-data; boundary=/)
    assert.equal(opciones.headers.get('X-CSRFToken'), 'demo')
    const cuerpo = await new Response(opciones.body).text()
    assert.match(cuerpo, /constancia.pdf/)
    return Response.json({ codigo: 'de-prueba' }, { status: 201 })
  })
  const formulario = new FormData()
  formulario.set('adjunto', new File(['PDF'], 'constancia.pdf', { type: 'application/pdf' }))
  const salida = await api({
    request: new Request('https://ruta.example/api/solicitudes/', {
      method: 'POST', body: formulario, headers: { 'X-CSRFToken': 'demo' },
    }),
    env,
  })
  assert.equal(salida.status, 201)
})

test('Asistencia rechaza peticiones desde un origen ajeno o sin sesión', async (t) => {
  const fetchMock = t.mock.method(globalThis, 'fetch')
  assert.equal((await asistencia({ request: ejemploAsistencia('https://otro.example'), env })).status, 403)
  assert.equal((await asistencia({ request: ejemploAsistencia('https://ruta.example', ''), env })).status, 401)
  assert.equal(fetchMock.mock.callCount(), 0)
})

test('Asistencia valida la sesión y envía el secreto solo a su propio servicio', async (t) => {
  const fetchMock = t.mock.method(globalThis, 'fetch', async (url, opciones) => {
    if (url.host === 'tramites.example') {
      assert.deepEqual(opciones.headers, { Cookie: 'sessionid=una-sesion', Accept: 'application/json' })
      return Response.json({ usuario: 'estudiante-demo' })
    }
    assert.equal(url.href, 'https://asistencia.example/clasificar')
    assert.equal(opciones.headers['X-RUTA-Asistencia-Token'], 'token-de-prueba')
    assert.equal(opciones.headers.Cookie, undefined)
    return Response.json({ resultado: 'sugerencia' })
  })
  assert.equal((await asistencia({ request: ejemploAsistencia(), env })).status, 200)
  assert.equal(fetchMock.mock.callCount(), 2)
})
