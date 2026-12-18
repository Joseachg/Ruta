import { useCallback, useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { History, Paperclip, RefreshCw, Send } from 'lucide-react'
import { revisarEstructuraPdf, mensajeDeError, obtenerSolicitud, subsanarSolicitud } from './api'
import type { Solicitud } from './api'
import { Estado } from './ElementosTramite'
import { validarAntesDeEnviar } from './camposPlantillaPdf'
import { MATRICULA } from './api'
import { FichaAcademica } from './Academico'
import RevisionIA from './RevisionIA'
import ResultadoIA from './ResultadoIA'
import { Entrega } from './Constancia'
import DocumentoAdjunto from './DocumentoAdjunto'
import AyudaContextual from './AyudaContextual'

const fecha = new Intl.DateTimeFormat('es-PE', { dateStyle: 'medium', timeStyle: 'short' })

function Correccion({ csrf, codigo, tramite, creditos, alActualizar }: {
  csrf: string
  codigo: string
  creditos?: number
  tramite: string
  alActualizar: (solicitud: Solicitud) => void
}) {
  const [ocupado, setOcupado] = useState(false)
  const [error, setError] = useState('')
  const intento = useRef<{ archivo: File; id: string } | null>(null)
  const archivoInput = useRef<HTMLInputElement>(null)
  const [archivoElegido, setArchivoElegido] = useState<File | null>(null)
  const [version, setVersion] = useState(0)
  const [analisis, setAnalisis] = useState<{ archivo: File; recibo: string } | null>(null)
  const vincularAnalisis = useCallback((recibo: string) => {
    if (archivoElegido) setAnalisis({ archivo: archivoElegido, recibo })
  }, [archivoElegido])

  async function subsanar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const archivo = archivoInput.current?.files?.[0]
    if (ocupado) return
    if (!(archivo instanceof File)) return
    if (intento.current?.archivo !== archivo) intento.current = { archivo, id: crypto.randomUUID() }
    setError('')
    setOcupado(true)
    try {
      const errorPdf = await revisarEstructuraPdf(archivo)
      if (!errorPdf) await validarAntesDeEnviar(archivo, tramite)
      if (errorPdf) throw new Error(errorPdf)
      alActualizar(await subsanarSolicitud(csrf, codigo, intento.current.id, archivo,
        analisis?.archivo === archivo ? analisis.recibo : ''))
    } catch (error) {
      setError(mensajeDeError(error))
    } finally {
      setOcupado(false)
    }
  }

  return (
    <form className="formulario correccion" onSubmit={subsanar}>
      <h3 className="con-icono"><Paperclip aria-hidden="true" /> Entrega la corrección</h3>
      {tramite === MATRICULA && <p>Verifica tu perfil y adjunta el comprobante para reenviar la matrícula.</p>}
      <label htmlFor="pdf-corregido">PDF corregido</label>
      <input id="pdf-corregido" type="file" accept=".pdf,application/pdf" ref={archivoInput} required disabled={ocupado}
        onChange={() => {
          setArchivoElegido(archivoInput.current?.files?.[0] ?? null)
          setVersion((actual) => actual + 1)
          setAnalisis(null)
        }} />
      <RevisionIA csrf={csrf} creditos={creditos} key={version} archivo={archivoElegido} tramite={tramite} alAnalizar={vincularAnalisis} />
      <button className="con-icono" disabled={ocupado}><Send aria-hidden="true" /> {ocupado ? 'Enviando…' : 'Enviar corrección'}</button>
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
      {solicitud.constancia && <Entrega documento={solicitud.constancia} />}
      <dl>
        <dt>Código de seguimiento</dt><dd className="codigo">{solicitud.codigo}</dd>
        <dt>Estado actual</dt><dd><Estado codigo={solicitud.estado_codigo} nombre={solicitud.estado} /></dd>
      </dl>
      {solicitud.estado_codigo === 'observada' && <p className="observacion">
        <strong>Corrección solicitada</strong><br />{solicitud.historial.at(-1)?.observacion}
      </p>}
      {solicitud.estado_codigo === 'observada' && <Correccion creditos={solicitud.creditos ?? undefined} csrf={csrf} codigo={solicitud.codigo} tramite={solicitud.tramite_clave} alActualizar={(actual) => {
        alActualizar(actual)
        setAviso('Corrección enviada. Conservas el mismo código de seguimiento.')
      }} />}
      {solicitud.estado_codigo === 'subsanada' && <p role="status" className="exito">{aviso}</p>}
      <button className="secundario con-icono" type="button" disabled={actualizando} onClick={actualizar}>
        <RefreshCw aria-hidden="true" /> {actualizando ? 'Actualizando…' : 'Actualizar estado'}
      </button>
      {error && <p role="alert" className="error">{error}</p>}
      <h3 className="con-icono"><History aria-hidden="true" /> Historial</h3>
      <ol className="historial">
        {solicitud.historial.map((item, indice) => (
          <li key={indice}>
            <strong>{item.estado}</strong>
            <time dateTime={item.ocurrido_en}>{fecha.format(new Date(item.ocurrido_en))}</time>
            {item.observacion && <p className="observacion">{item.observacion}</p>}
            {item.ficha && <details><summary>Matrícula presentada</summary><FichaAcademica ficha={item.ficha} /></details>}
            {item.adjunto && <DocumentoAdjunto adjunto={item.adjunto} />}
            {item.adjunto?.analisis && <details>
              <summary>Análisis IA guardado</summary>
              <ResultadoIA resultado={item.adjunto.analisis.analisis} />
            </details>}
          </li>
        ))}
      </ol>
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
      <AyudaContextual titulo={<h2 id="seguimiento">Seguimiento</h2>} asunto="estados de la solicitud">
        Si una solicitud está observada, encontrarás la indicación en el historial y podrás adjuntar una corrección con el mismo código.
      </AyudaContextual>
      {solicitud ? (
        <>
          <label htmlFor="solicitud">Solicitud</label>
          <select id="solicitud" value={codigo} onChange={(evento) => alSeleccionar(evento.target.value)}>
            {solicitudes.map((item) => <option key={item.codigo} value={item.codigo}>
              {item.estado} · {item.tramite} · {item.codigo.slice(0, 8)}
            </option>)}
          </select>
          <Detalle key={codigo} csrf={csrf} solicitud={solicitud} alActualizar={alActualizar} />
        </>
      ) : <p>Tus solicitudes aparecerán aquí después del primer envío.</p>}
    </section>
  )
}
