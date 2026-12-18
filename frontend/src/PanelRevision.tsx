import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { ArrowLeft, ArrowRight, Check, History, Inbox, MessageSquare, RefreshCw, ScanText, Search } from 'lucide-react'
import {
  analizarExpediente, mensajeDeError, obtenerBandeja, obtenerExpediente, resolverExpediente,
} from './api'
import type { AccionRevision, Adjunto, Bandeja, ExpedienteRevision } from './api'
import { Encabezado, Estado } from './ElementosTramite'
import { FichaAcademica } from './Academico'
import { LecturaPago } from './Pago'
import DecisionExpediente from './Decision'
import { Entrega } from './Constancia'
import ResultadoIA from './ResultadoIA'
import DocumentoAdjunto from './DocumentoAdjunto'
import AyudaContextual from './AyudaContextual'

const fecha = new Intl.DateTimeFormat('es-PE', { dateStyle: 'medium', timeStyle: 'short' })
const estados = [
  ['enviada', 'Enviadas'], ['en_revision', 'En revisión'], ['observada', 'Observadas'],
  ['subsanada', 'Subsanadas'], ['aprobada', 'Aprobadas'],
]

function Documento({ adjunto, puedeRevisar, alAnalizar }: {
  adjunto: Adjunto; puedeRevisar: boolean; alAnalizar: (id: string) => Promise<void>
}) {
  const [ocupado, setOcupado] = useState(false)
  const [mostrar, setMostrar] = useState(false)
  const [error, setError] = useState('')

  async function revisarDocumento() {
    setOcupado(true)
    setError('')
    try {
      await alAnalizar(adjunto.id)
      setMostrar(true)
    } catch (error) {
      setError(mensajeDeError(error))
    } finally {
      setOcupado(false)
    }
  }

  return (
    <div className="documento-version">
      <DocumentoAdjunto adjunto={adjunto} />
      {adjunto.pago && <LecturaPago pago={adjunto.pago} />}
      <section className="respuesta revision-ia">
        <AyudaContextual asunto="análisis del documento" titulo={
          <h4 className="con-icono"><ScanText aria-hidden="true" /> Asistencia de IA</h4>
        }>
          Los hallazgos corresponden a esta versión del PDF y sirven de apoyo. La decisión del expediente queda a tu cargo.
        </AyudaContextual>
        {adjunto.analisis ? <details open={mostrar || undefined}>
          <summary>Ver hallazgos de esta versión</summary>
          <ResultadoIA resultado={adjunto.analisis.analisis} />
        </details> : puedeRevisar && <>
          <p className="ayuda">Envía texto y campos del PDF a Groq. Usa datos ficticios.</p>
          <button type="button" className="secundario" disabled={ocupado} onClick={revisarDocumento}>
            {ocupado ? 'Analizando PDF…' : 'Analizar PDF con IA'}
          </button>
          {error && <p role="alert" className="error">{error}</p>}
        </>}
        {!adjunto.analisis && !puedeRevisar && <p className="ayuda">Este PDF aún está pendiente de análisis.</p>}
      </section>
    </div>
  )
}

function Expediente({ codigo, csrf, puedeRevisar, alResolver }: {
  codigo: string; csrf: string; puedeRevisar: boolean; alResolver: () => void
}) {
  const [datos, setDatos] = useState<ExpedienteRevision | null>(null)
  const [observacion, setObservacion] = useState('')
  const [accionPendiente, setAccionPendiente] = useState<Exclude<AccionRevision, 'iniciar'> | null>(null)
  const [ocupado, setOcupado] = useState(false)
  const [error, setError] = useState('')
  const [aviso, setAviso] = useState('')
  const [recarga, setRecarga] = useState(0)
  const [actualizando, setActualizando] = useState(true)

  useEffect(() => {
    let activo = true
    obtenerExpediente(codigo).then((expediente) => {
      if (activo) incorporar(expediente)
    }).catch((error: unknown) => { if (activo) setError(mensajeDeError(error)) })
      .finally(() => { if (activo) setActualizando(false) })
    return () => { activo = false }
  }, [codigo, recarga])

  function incorporar(actual: ExpedienteRevision) {
    setDatos((previo) => {
      if (!previo) return actual
      const vigente = previo.historial.length > actual.historial.length ? previo : actual
      const analisis = new Map([...previo.historial, ...actual.historial].flatMap(({ adjunto }) =>
        adjunto?.analisis ? [[adjunto.id, adjunto.analisis] as const] : []))
      return {
        ...vigente,
        historial: vigente.historial.map((evento) => evento.adjunto ? {
          ...evento, adjunto: { ...evento.adjunto, analisis: analisis.get(evento.adjunto.id) ?? null },
        } : evento),
      }
    })
  }

  async function guardar(accion: AccionRevision) {
    setOcupado(true)
    setError('')
    setAviso('')
    try {
      incorporar(await resolverExpediente(csrf, codigo, accion, accion === 'observar' ? observacion.trim() : ''))
      setAccionPendiente(null)
      setObservacion('')
      setAviso(accion === 'observar' ? 'Observación enviada al estudiante.' : accion === 'aprobar' ? 'Solicitud aprobada.' : 'Revisión iniciada.')
      alResolver()
    } catch (error) {
      setError(mensajeDeError(error))
      setAccionPendiente(null)
      setRecarga((id) => id + 1)
    } finally {
      setOcupado(false)
    }
  }

  if (!datos) return <section className="panel">
    {error ? <><p role="alert" className="error">{error}</p>
      <button className="secundario" onClick={() => { setError(''); setRecarga((id) => id + 1) }}>Reintentar</button>
    </> : <p role="status">Abriendo expediente…</p>}
  </section>

  const enRevision = datos.estado_codigo === 'en_revision'
  const puedeIniciar = ['enviada', 'subsanada'].includes(datos.estado_codigo)

  return (
    <article className="panel expediente">
      <header className="encabezado-expediente">
        <div><h2>{datos.tramite}</h2><p className="ayuda">{datos.titular}</p></div>
        <Estado codigo={datos.estado_codigo} nombre={datos.estado} />
      </header>
      {datos.constancia && <Entrega documento={datos.constancia} />}
      {puedeRevisar && (puedeIniciar || enRevision) && <section className="resolucion" aria-label="Decisión del expediente">
        {puedeIniciar ? <button className="iniciar" type="button" disabled={ocupado || actualizando} onClick={() => guardar('iniciar')}>
          {ocupado ? 'Iniciando…' : 'Iniciar revisión'}
        </button> : <div className="acciones">
          <button type="button" className="con-icono aprobar" aria-haspopup="dialog" disabled={ocupado || actualizando}
            onClick={() => { setError(''); setAccionPendiente('aprobar') }}><Check aria-hidden="true" /> Aprobar solicitud</button>
          <button type="button" className="con-icono observar" aria-haspopup="dialog" disabled={ocupado || actualizando}
            onClick={() => { setError(''); setAccionPendiente('observar') }}><MessageSquare aria-hidden="true" /> Solicitar corrección</button>
        </div>}
        {enRevision && accionPendiente && <DecisionExpediente datos={datos} accion={accionPendiente}
          ocupado={ocupado} error={error} observacion={observacion} cambiar={setObservacion}
          cerrar={() => { setAccionPendiente(null); setError('') }} guardar={guardar} />}
      </section>}
      {datos.estado_codigo === 'observada' && <p className="observacion">En espera de la corrección del estudiante.</p>}
      <p role="status" className="exito">{aviso}</p>
      {error && !accionPendiente && <p role="alert" className="error">{error}</p>}
      <dl>
        <dt>Código de seguimiento</dt><dd className="codigo">{datos.codigo}</dd>
        {datos.creditos && <><dt>Créditos solicitados</dt><dd>{datos.creditos}</dd></>}
        <dt>Motivo de la solicitud</dt><dd>{datos.motivo}</dd>
      </dl>
      <div className="encabezado-expediente">
        <h3 className="con-icono"><History aria-hidden="true" /> Historial y documentos</h3>
        <button type="button" className="enlace con-icono" disabled={actualizando || ocupado} onClick={() => {
          setError('')
          setAviso('')
          setActualizando(true)
          setRecarga((id) => id + 1)
        }}><RefreshCw aria-hidden="true" /> {actualizando ? 'Actualizando…' : 'Actualizar expediente'}</button>
      </div>
      <ol className="historial">
        {[...datos.historial].reverse().map((evento, indice) => (
          <li key={evento.adjunto?.id ?? evento.ocurrido_en + indice}>
            <strong>{evento.estado}</strong>
            <time dateTime={evento.ocurrido_en}>{fecha.format(new Date(evento.ocurrido_en))}</time>
            {evento.observacion && <p className="observacion">{evento.observacion}</p>}
            {evento.ficha && <FichaAcademica ficha={evento.ficha} />}
            {evento.adjunto && <Documento adjunto={evento.adjunto} puedeRevisar={puedeRevisar}
              alAnalizar={async (id) => incorporar(await analizarExpediente(csrf, codigo, id))} />}
          </li>
        ))}
      </ol>
    </article>
  )
}

export default function PanelRevision({ csrf, destino, filtro, refrescar }: { csrf: string; destino: string; filtro: string; refrescar: () => void }) {
  const [bandeja, setBandeja] = useState<Bandeja | null>(null)
  const [pagina, setPagina] = useState(1)
  const [estado, setEstado] = useState(filtro)
  const [tipo, elegir] = useState('')
  const [texto, setTexto] = useState('')
  const [busqueda, setBusqueda] = useState('')
  const [codigo, setCodigo] = useState(destino)
  const [recarga, setRecarga] = useState(0)
  const [cargando, setCargando] = useState(true)
  const panel = useRef<HTMLDivElement>(null)
  const tituloBandeja = useRef<HTMLHeadingElement>(null)
  const [detalleAbierto, setDetalleAbierto] = useState(Boolean(destino))
  const [error, setError] = useState('')

  useEffect(() => {
    let activo = true
    obtenerBandeja(pagina, estado, busqueda, tipo).then((datos) => {
      if (activo) setBandeja(datos)
    }).catch((error: unknown) => { if (activo) setError(mensajeDeError(error)) })
      .finally(() => { if (activo) setCargando(false) })
    return () => { activo = false }
  }, [pagina, estado, busqueda, recarga, tipo])

  useEffect(() => {
    if (!codigo) return
    if (detalleAbierto) panel.current?.focus()
    else tituloBandeja.current?.focus()
  }, [codigo, detalleAbierto])

  function recargar(nuevaPagina = 1) {
    setCargando(true)
    setError('')
    setPagina(nuevaPagina)
    setRecarga((id) => id + 1)
  }

  function buscar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    setBusqueda(texto.trim())
    recargar()
  }

  return (
    <>
      <Encabezado area="Mesa de trámites" titulo="Panel de revisión" />
      <div className="espacio espacio-revision" data-detalle={detalleAbierto}>
        <section className="panel bandeja" aria-labelledby="bandeja">
          <AyudaContextual asunto="bandeja de revisión" titulo={
            <h2 id="bandeja" tabIndex={-1} ref={tituloBandeja} className="con-icono"><Inbox aria-hidden="true" /> Solicitudes recibidas</h2>
          }>
            Busca por nombre de usuario o pega el código de seguimiento completo. Usa el filtro para ver las solicitudes de un estado específico.
          </AyudaContextual>
          <form className="formulario" onSubmit={buscar}>
            <label htmlFor="busqueda">Usuario o código completo</label>
            <div className="busqueda">
              <input id="busqueda" value={texto} onChange={(evento) => setTexto(evento.target.value)} maxLength={150} />
              <button type="submit" className="secundario con-icono"><Search aria-hidden="true" /> Buscar</button>
            </div>
            <label htmlFor="tipo-filtro">Trámite</label>
            <select id="tipo-filtro" value={tipo} onChange={e => { elegir(e.target.value); recargar() }}>
              <option value="">Todos los trámites</option>
              <option value="constancia-de-estudios-demo">Constancia de estudios</option>
              <option value="constancia-matricula">Constancia de matrícula</option>
              <option value="convalidacion-de-cursos-demo">Convalidación de cursos</option>
            </select>
            <label htmlFor="estado-filtro">Estado</label>
            <select id="estado-filtro" value={estado} onChange={(evento) => { setEstado(evento.target.value); recargar() }}>
              <option value="">Todos los estados</option>
              {estados.map(([valor, titulo]) => <option key={valor} value={valor}>{titulo}</option>)}
            </select>
          </form>
          {cargando && <p role="status" className="ayuda">Actualizando bandeja…</p>}
          {error && <p role="alert" className="error">{error}</p>}
          {!cargando && !error && bandeja && <p className="ayuda">{bandeja.count} {bandeja.count === 1 ? 'solicitud' : 'solicitudes'}</p>}
          {!cargando && !error && bandeja?.count === 0 && <p>No hay expedientes con estos filtros.</p>}
          <ul className="expedientes" aria-label="Expedientes">
            {bandeja?.results.map((item) => (
              <li key={item.codigo}>
                <button type="button" aria-pressed={codigo === item.codigo} onClick={() => {
                  if (codigo === item.codigo && detalleAbierto) panel.current?.focus()
                  setCodigo(item.codigo)
                  setDetalleAbierto(true)
                }}>
                  <strong>{item.tramite}</strong>
                  <ArrowRight className="flecha-expediente" aria-hidden="true" />
                  <small>{item.titular} · {item.codigo.slice(0, 8)}</small>
                  <Estado codigo={item.estado_codigo} nombre={item.estado} />
                </button>
              </li>
            ))}
          </ul>
          <div className="acciones">
            {bandeja?.previous && <button className="secundario" disabled={cargando} onClick={() => recargar(pagina - 1)}>Anterior</button>}
            {bandeja?.next && <button className="secundario" disabled={cargando} onClick={() => recargar(pagina + 1)}>Siguiente</button>}
            <button className="enlace con-icono" onClick={() => recargar()} disabled={cargando}><RefreshCw aria-hidden="true" /> Actualizar bandeja</button>
          </div>
        </section>
        <div className="detalle-bandeja" role="region" ref={panel} tabIndex={-1} aria-label="Detalle del expediente">
          <button type="button" className="secundario con-icono volver-bandeja" onClick={() => setDetalleAbierto(false)}><ArrowLeft aria-hidden="true" /> Volver a la bandeja</button>
          {codigo ? <Expediente key={codigo} codigo={codigo} csrf={csrf} puedeRevisar={bandeja?.puede_revisar ?? false}
            alResolver={() => { recargar(); refrescar() }} /> : <section className="panel sin-expediente">
            <Inbox aria-hidden="true" /><h2>Selecciona una solicitud</h2><p className="ayuda">Aquí podrás consultar los documentos y el historial del trámite.</p>
          </section>}
        </div>
      </div>
    </>
  )
}
