import { useCallback, useEffect, useState } from 'react'
import { ArrowRight, Compass, FilePlus2 } from 'lucide-react'
import { ESTUDIOS, mensajeDeError, obtenerCatalogo, obtenerFicha, obtenerSolicitud, obtenerSolicitudes } from './api'
import type { Ficha, Solicitud, Tramite } from './api'
import type { Vista } from './Portal'
import { Encabezado, Estado } from './ElementosTramite'
import { FichaAcademica } from './Academico'
import { Entrega } from './Constancia'
import DocumentoAdjunto from './DocumentoAdjunto'
import NuevaSolicitud from './NuevaSolicitud'
import Seguimiento from './Seguimiento'
import { Asistente } from './Orientacion'

type Props = { csrf: string; vista: Vista; destino: string; ir: (vista: Vista, codigo?: string) => void }

export default function MesaTramites({ csrf, vista, destino, ir }: Props) {
  const [catalogo, setCatalogo] = useState<Tramite[]>([])
  const [solicitudes, setSolicitudes] = useState<Solicitud[]>([])
  const [codigo, setCodigo] = useState('')
  const [tramite, setTramite] = useState('')
  const [ficha, ponerFicha] = useState<Ficha | null>(null)
  const [cargando, setCargando] = useState(true)
  const [error, setError] = useState('')
  const [enviado, marcar] = useState('')
  const [pagina, paginar] = useState(0)
  const [hayMas, siguiente] = useState(false)
  useEffect(() => { paginar(0) }, [vista, destino])

  useEffect(() => {
    let activo = true
    setError('')
    const offset = ['archivos','seguimiento'].includes(vista) ? pagina * 50 : 0
    Promise.all([obtenerCatalogo(), obtenerSolicitudes(offset), obtenerFicha(),
      destino && vista === 'seguimiento' ? obtenerSolicitud(destino) : null])
      .then(([tipos, propias, perfil, detalle]) => {
        if (!activo) return
        ponerFicha(perfil.ficha)
        setCatalogo(tipos)
        setTramite(prev => tipos.some(t => t.clave === prev) ? prev :
          tipos.find(t => t.clave === ESTUDIOS)?.clave ?? tipos[0]?.clave ?? '')
        siguiente(propias.length > 50)
        const filas = propias.slice(0,50)
        setSolicitudes(detalle && !filas.some(s => s.codigo === detalle.codigo) ? [detalle,...filas] : filas)
        setCodigo(prev => detalle?.codigo ?? (filas.some(s => s.codigo === prev) ? prev : filas[0]?.codigo ?? ''))
      })
      .catch(e => { if (activo) setError(mensajeDeError(e)) })
      .finally(() => { if (activo) setCargando(false) })
    return () => { activo = false }
  }, [vista, destino, pagina])

  function alEnviar(solicitud: Solicitud) {
    setSolicitudes(actuales => [solicitud,...actuales.filter(s => s.codigo !== solicitud.codigo)])
    setCodigo(solicitud.codigo)
    marcar(solicitud.codigo)
    ir('seguimiento', solicitud.codigo)
  }

  const alActualizar = useCallback((solicitud: Solicitud) => {
    if (solicitud.estado_codigo !== 'enviada') marcar('')
    setSolicitudes(actuales => actuales.map(item =>
      item.codigo === solicitud.codigo && solicitud.historial.length >= item.historial.length ? solicitud : item
    ))
  }, [])
  if (cargando) return <p role="status">Cargando tus trámites…</p>
  const porCorregir = solicitudes.filter(s => s.estado_codigo === 'observada')
  const emitidas = solicitudes.filter(s => s.constancia)
  return <>
    {error && <p role="alert" className="error">{error} Recarga la página para reintentar.</p>}
    {vista === 'inicio' && <>
      <Encabezado area="Portal del estudiante" titulo="Mi espacio">
        <button className="con-icono" onClick={() => ir('nueva')}><FilePlus2 aria-hidden="true" /> Nueva solicitud</button>
      </Encabezado>
      <div className="espacio espacio-estudiante">
        <section className="panel">
          <h2>Solicitudes recientes</h2>
          {porCorregir.length > 0 && <button className="enlace" onClick={() => ir('seguimiento', porCorregir[0].codigo)}>
            Revisar correcciones pendientes ({porCorregir.length})</button>}
          {!solicitudes.length && <p>Tu primera solicitud aparecerá aquí.</p>}
          {solicitudes.slice(0,5).map(s => <button className="fila-portal" key={s.codigo} onClick={() => ir('seguimiento', s.codigo)}>
            <span>{s.tramite}<small>{new Date(s.creada_en).toLocaleDateString('es-PE')} · {s.codigo.slice(0,8)}</small></span>
            <Estado codigo={s.estado_codigo} nombre={s.estado} /><ArrowRight aria-hidden="true" />
          </button>)}
          {!!solicitudes.length && <button className="enlace" onClick={() => ir('seguimiento')}>Ver mis solicitudes</button>}
        </section>
        <aside className="panel resumen-ficha">
          <p className="subtitulo">Ficha académica</p>
          <h2>{ficha?.nombres ?? 'Matrícula pendiente'}</h2>
          {ficha && <><p>{ficha.carrera}</p><p>Semestre {ficha.semestre} · {ficha.cursos.length} cursos</p></>}
          <button className="enlace" onClick={() => ir('perfil')}>Consultar mi perfil</button>
          <button className="secundario con-icono" onClick={() => ir('archivos')}>Mis documentos <ArrowRight aria-hidden="true"/></button>
        </aside>
      </div>
    </>}
    {vista === 'perfil' && <><Encabezado area="Estudiante" titulo="Mi perfil" />
      <p className="ayuda">Ficha de consulta personal. Para tramitar una constancia, abre Nueva solicitud.</p>
      <section className="panel"><FichaAcademica ficha={ficha} /><p className="ayuda">Si algún dato es incorrecto, solicita su actualización a la oficina académica.</p></section></>}
    {vista === 'archivos' && <>
      <Encabezado area="Archivo personal" titulo="Mis documentos" />
      <section className="panel archivos">
        <h2>Constancias emitidas</h2>
        {!emitidas.length && <p className="ayuda">No hay constancias emitidas en este grupo de solicitudes.</p>}
        {emitidas.map(s => <div key={s.codigo}><p>{s.codigo.slice(0,8)} · {new Date(s.creada_en).toLocaleDateString('es-PE')}</p>
          <Entrega documento={s.constancia!} /></div>)}
        <h2>Documentos enviados</h2>
        {!solicitudes.some(s => s.historial.some(e => e.adjunto)) && <p className="ayuda">Sin archivos adjuntos.</p>}
        {solicitudes.map(s => s.historial.some(e => e.adjunto) && <details key={s.codigo}>
          <summary>{s.tramite} · {s.codigo.slice(0,8)}</summary>
          {s.historial.map(e => e.adjunto && <div key={e.adjunto.id}><small>{e.estado} · {new Date(e.ocurrido_en).toLocaleDateString('es-PE')}</small><DocumentoAdjunto adjunto={e.adjunto}/></div>)}
        </details>)}
        <div className="acciones">{pagina > 0 && <button onClick={() => paginar(pagina-1)}>Anteriores</button>}
          {hayMas && <button onClick={() => paginar(pagina+1)}>Siguientes</button>}</div>
      </section>
    </>}
    {vista === 'nueva' && <Encabezado area="Estudiante" titulo="Nueva solicitud">
      <a className="con-icono enlace-orientador" href="#titulo-asistente"><Compass aria-hidden="true" /> Orientación</a>
    </Encabezado>}
    <div className="espacio espacio-estudiante" hidden={vista !== 'nueva'}>
      <NuevaSolicitud key={tramite} csrf={csrf} ficha={ficha} catalogo={catalogo} tramite={tramite} alCambiar={setTramite} alEnviar={alEnviar} />
      <Asistente key={'guia-' + tramite} seleccionado={tramite} catalogo={catalogo} alConfirmar={clave => { setTramite(clave); document.getElementById('tramite')?.focus() }} />
    </div>
    {vista === 'seguimiento' && <>
      <Encabezado area="Seguimiento" titulo="Mis solicitudes" />
      {enviado && enviado === codigo && solicitudes.find(s => s.codigo === codigo)?.estado_codigo === 'enviada' &&
        <p role="status" className="exito">Solicitud presentada. Guarda tu código de seguimiento.</p>}
      <div className="espacio espacio-seguimiento">
        <div className="acciones">{pagina > 0 && <button onClick={() => paginar(pagina-1)}>Anteriores</button>}
          {hayMas && <button onClick={() => paginar(pagina+1)}>Siguientes</button>}</div>
        <Seguimiento csrf={csrf} solicitudes={solicitudes} codigo={codigo} alSeleccionar={setCodigo} alActualizar={alActualizar}/>
      </div>
    </>}
  </>
}
