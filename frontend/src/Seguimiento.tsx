import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { descargarAdjunto, errorDePdf, mensajeDeError, obtenerSolicitud, subsanarSolicitud } from './api'
import type { Solicitud } from './api'

const fecha = new Intl.DateTimeFormat('es-PE', { dateStyle: 'medium', timeStyle: 'short' })

function Correccion({ csrf, codigo, alActualizar }: {
  csrf: string
  codigo: string
  alActualizar: (solicitud: Solicitud) => void
}) {
  const [ocupado, setOcupado] = useState(false)
  const [error, setError] = useState('')
  const intento = useRef<{ archivo: File; id: string } | null>(null)
  const archivoInput = useRef<HTMLInputElement>(null)

  async function subsanar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const archivo = archivoInput.current?.files?.[0]
    if (!(archivo instanceof File) || ocupado) return
    const errorPdf = errorDePdf(archivo)
    if (errorPdf) {
      setError(errorPdf)
      return
    }
    if (intento.current?.archivo !== archivo) intento.current = { archivo, id: crypto.randomUUID() }
    setError('')
    setOcupado(true)
    try {
      alActualizar(await subsanarSolicitud(csrf, codigo, intento.current.id, archivo))
    } catch (error) {
      setError(mensajeDeError(error))
    } finally {
      setOcupado(false)
    }
  }

  return (
    <form className="formulario correccion" onSubmit={subsanar}>
      <h3>Entrega la corrección</h3>
      <label htmlFor="pdf-corregido">PDF corregido</label>
      <input id="pdf-corregido" type="file" accept=".pdf,application/pdf" ref={archivoInput} required disabled={ocupado} />
      <button disabled={ocupado}>{ocupado ? 'Enviando…' : 'Enviar corrección'}</button>
      {error && <p role="alert" className="error">{error}</p>}
    </form>
  )
}

function Detalle({ csrf, solicitud, alActualizar }: {
  csrf: string
  solicitud: Solicitud
  alActualizar: (solicitud: Solicitud) => void
}) {
  const [actualizando, setActualizando] = useState(false)
  const [error, setError] = useState('')
  const [aviso, setAviso] = useState('')
  const codigo = solicitud.codigo

  useEffect(() => {
    let activo = true
    const alVolver = () => {
      if (document.visibilityState !== 'visible') return
      obtenerSolicitud(codigo).then((actual) => {
        if (activo) alActualizar(actual)
      }).catch(() => {
        // El botón permite reintentar y muestra el error si la consulta falla.
      })
    }
    window.addEventListener('focus', alVolver)
    return () => {
      activo = false
      window.removeEventListener('focus', alVolver)
    }
  }, [codigo, alActualizar])

  async function actualizar() {
    setActualizando(true)
    setError('')
    setAviso('')
    try {
      alActualizar(await obtenerSolicitud(solicitud.codigo))
    } catch (error) {
      setError(mensajeDeError(error))
    } finally {
      setActualizando(false)
    }
  }

  return (
    <>
      <dl>
        <dt>Código de seguimiento</dt><dd className="codigo">{solicitud.codigo}</dd>
        <dt>Estado actual</dt><dd><strong className="estado">{solicitud.estado}</strong></dd>
      </dl>
      <h3>Historial</h3>
      <ol className="historial">
        {solicitud.historial.map((item, indice) => (
          <li key={indice}>
            <strong>{item.estado}</strong>
            <time dateTime={item.ocurrido_en}>{fecha.format(new Date(item.ocurrido_en))}</time>
            {item.observacion && <p className="observacion">{item.observacion}</p>}
            {item.adjunto && <a className="documento" href={descargarAdjunto(item.adjunto)}>{item.adjunto.nombre}</a>}
          </li>
        ))}
      </ol>
      {solicitud.estado_codigo === 'observada' && <Correccion csrf={csrf} codigo={solicitud.codigo} alActualizar={(actual) => {
        alActualizar(actual)
        setAviso('Corrección enviada. Conservas el mismo código de seguimiento.')
      }} />}
      <p role="status" className="exito">{aviso}</p>
      <button className="secundario" type="button" disabled={actualizando} onClick={actualizar}>
        {actualizando ? 'Actualizando…' : 'Actualizar estado'}
      </button>
      {error && <p role="alert" className="error">{error}</p>}
    </>
  )
}

export default function Seguimiento({ csrf, solicitudes, codigo, alSeleccionar, alActualizar }: {
  csrf: string
  solicitudes: Solicitud[]
  codigo: string
  alSeleccionar: (codigo: string) => void
  alActualizar: (solicitud: Solicitud) => void
}) {
  const solicitud = solicitudes.find((item) => item.codigo === codigo)
  return (
    <section className="panel seguimiento" aria-labelledby="seguimiento">
      <h2 id="seguimiento">Seguimiento</h2>
      {solicitud ? (
        <>
          <label htmlFor="solicitud">Solicitud</label>
          <select id="solicitud" value={codigo} onChange={(evento) => alSeleccionar(evento.target.value)}>
            {solicitudes.map((item) => <option key={item.codigo} value={item.codigo}>
              {item.tramite} · {item.codigo.slice(0, 8)}
            </option>)}
          </select>
          <Detalle key={codigo} csrf={csrf} solicitud={solicitud} alActualizar={alActualizar} />
        </>
      ) : <p>Tus solicitudes aparecerán aquí después del primer envío.</p>}
    </section>
  )
}
