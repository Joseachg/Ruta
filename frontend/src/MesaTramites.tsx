import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { enviarSolicitud, mensajeDeError, obtenerCatalogo, obtenerSolicitud, obtenerSolicitudes } from './api'
import type { Solicitud, Tramite } from './api'

const fecha = new Intl.DateTimeFormat('es-PE', { dateStyle: 'medium', timeStyle: 'short' })

export default function MesaTramites({ csrf }: { csrf: string }) {
  const [catalogo, setCatalogo] = useState<Tramite[]>([])
  const [solicitudes, setSolicitudes] = useState<Solicitud[]>([])
  const [seleccionada, setSeleccionada] = useState<Solicitud | null>(null)
  const [tramite, setTramite] = useState('')
  const [motivo, setMotivo] = useState('')
  const [confirmado, setConfirmado] = useState(false)
  const [cargando, setCargando] = useState(true)
  const [enviando, setEnviando] = useState(false)
  const [actualizando, setActualizando] = useState(false)
  const [errorCarga, setErrorCarga] = useState('')
  const [errorEnvio, setErrorEnvio] = useState('')
  const [errorSeguimiento, setErrorSeguimiento] = useState('')
  const [aviso, setAviso] = useState('')
  const intento = useRef<{ tramite: string; motivo: string; id: string } | null>(null)

  useEffect(() => {
    let activo = true
    Promise.all([obtenerCatalogo(), obtenerSolicitudes()])
      .then(([tipos, propias]) => {
        if (!activo) return
        setCatalogo(tipos)
        setTramite(tipos[0]?.clave ?? '')
        setSolicitudes(propias)
        setSeleccionada(propias[0] ?? null)
      })
      .catch((error: unknown) => { if (activo) setErrorCarga(mensajeDeError(error)) })
      .finally(() => { if (activo) setCargando(false) })
    return () => { activo = false }
  }, [])

  async function registrar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    if (!confirmado || enviando) return
    const texto = motivo.trim()
    if (!tramite || !texto) {
      setErrorEnvio('Selecciona un trámite y describe el motivo de la solicitud.')
      return
    }

    if (intento.current?.tramite !== tramite || intento.current?.motivo !== texto) {
      intento.current = { tramite, motivo: texto, id: crypto.randomUUID() }
    }

    setEnviando(true)
    setErrorEnvio('')
    setAviso('')
    try {
      const nueva = await enviarSolicitud(csrf, tramite, texto, intento.current.id)
      setSolicitudes((actuales) => [nueva, ...actuales.filter((item) => item.codigo !== nueva.codigo)])
      setSeleccionada(nueva)
      setMotivo('')
      setConfirmado(false)
      setAviso('Solicitud enviada. Tu código está en el historial.')
      intento.current = null
    } catch (error) {
      setErrorEnvio(mensajeDeError(error))
    } finally {
      setEnviando(false)
    }
  }

  async function actualizar() {
    if (!seleccionada) return
    const codigo = seleccionada.codigo
    setActualizando(true)
    setErrorSeguimiento('')
    try {
      const actual = await obtenerSolicitud(codigo)
      setSolicitudes((lista) => lista.map((item) => item.codigo === codigo ? actual : item))
      setSeleccionada((item) => item?.codigo === codigo ? actual : item)
    } catch (error) {
      setErrorSeguimiento(mensajeDeError(error))
    } finally {
      setActualizando(false)
    }
  }

  if (cargando) return <p role="status">Cargando tus trámites…</p>
  if (errorCarga) return <p role="alert" className="error">{errorCarga} Recarga la página para reintentar.</p>

  return (
    <>
      <h1>Mis trámites</h1>
      <p className="introduccion">Solicita una constancia de estudios y consulta el avance de tu expediente.</p>
      <div className="espacio">
        <form className="panel formulario" onSubmit={registrar}>
          <h2>Nueva solicitud</h2>
          {catalogo.length === 0 ? <p>El catálogo todavía no tiene trámites disponibles.</p> : (
            <>
              <label htmlFor="tramite">Trámite</label>
              <select id="tramite" value={tramite} onChange={(evento) => setTramite(evento.target.value)} disabled={enviando}>
                {catalogo.map((item) => <option key={item.clave} value={item.clave}>{item.nombre}</option>)}
              </select>
              <p className="ayuda">{catalogo.find((item) => item.clave === tramite)?.indicaciones}</p>
              <label htmlFor="motivo">Motivo de la solicitud</label>
              <textarea id="motivo" value={motivo} onChange={(evento) => setMotivo(evento.target.value)} rows={4} maxLength={500} disabled={enviando} required />
              <label className="confirmacion">
                <input type="checkbox" checked={confirmado} onChange={(evento) => setConfirmado(evento.target.checked)} disabled={enviando} required />
                Confirmo el envío de esta solicitud de prueba.
              </label>
              <button disabled={enviando || !confirmado}>{enviando ? 'Enviando…' : 'Enviar solicitud'}</button>
              {errorEnvio && <p role="alert" className="error">{errorEnvio}</p>}
              <p role="status" className="exito">{aviso}</p>
            </>
          )}
        </form>
        <section className="panel seguimiento" aria-labelledby="seguimiento">
          <h2 id="seguimiento">Seguimiento</h2>
          {seleccionada ? (
            <>
              <label htmlFor="solicitud">Solicitud</label>
              <select id="solicitud" value={seleccionada.codigo} onChange={(evento) =>
                setSeleccionada(solicitudes.find((item) => item.codigo === evento.target.value) ?? null)}>
                {solicitudes.map((item) => <option key={item.codigo} value={item.codigo}>
                  {item.tramite} · {item.codigo.slice(0, 8)}
                </option>)}
              </select>
              <dl>
                <dt>Código de seguimiento</dt><dd className="codigo">{seleccionada.codigo}</dd>
                <dt>Estado actual</dt><dd><strong>{seleccionada.estado}</strong></dd>
              </dl>
              <h3>Historial</h3>
              <ol className="historial">
                {seleccionada.historial.map((item, indice) => (
                  <li key={indice}>
                    <strong>{item.estado}</strong>
                    <time dateTime={item.ocurrido_en}>{fecha.format(new Date(item.ocurrido_en))}</time>
                  </li>
                ))}
              </ol>
              <button className="secundario" type="button" disabled={actualizando} onClick={actualizar}>
                {actualizando ? 'Actualizando…' : 'Actualizar estado'}
              </button>
              {errorSeguimiento && <p role="alert" className="error">{errorSeguimiento}</p>}
            </>
          ) : <p>Tus solicitudes aparecerán aquí después del primer envío.</p>}
        </section>
      </div>
    </>
  )
}
