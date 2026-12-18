import { useCallback, useEffect, useRef, useState } from 'react'
import { ArrowRight, Bell, BookOpen, ClipboardList, Files, GraduationCap, Home, Inbox, Plus, Users } from 'lucide-react'
import type { Aviso, PortalDatos, Rol } from './api'
import { leerAviso, mensajeDeError, obtenerPortal } from './api'
import { Catalogo, Perfiles } from './Academico'
import MesaTramites from './MesaTramites'
import PanelRevision from './PanelRevision'
import { Encabezado } from './ElementosTramite'
import './portal.css'

const secciones = {
  inicio: [Home, 'Inicio'], nueva: [Plus, 'Nueva solicitud'], seguimiento: [ClipboardList, 'Mis solicitudes'],
  archivos: [Files, 'Mis documentos'], perfil: [GraduationCap, 'Mi perfil'], avisos: [Bell, 'Notificaciones'],
  bandeja: [Inbox, 'Bandeja'], perfiles: [Users, 'Estudiantes'], catalogo: [BookOpen, 'Trámites'],
} as const
export type Vista = keyof typeof secciones
const fecha = new Intl.DateTimeFormat('es-PE',{dateStyle:'medium',timeStyle:'short'})
const filtros = [
  ['enviada','Recibidas'], ['subsanada','Corregidas'], ['en_revision','En revisión'],
  ['observada','Observadas'], ['aprobada','Aprobadas'],
]

export default function Portal({ csrf, rol }: { csrf: string; rol: Rol }) {
  const admin = rol === 'revisor'
  const [vista, seleccionar] = useState<Vista>('inicio')
  const [destino, abrir] = useState('')
  const [estado, filtrar] = useState('')
  const [datos, actualizar] = useState<PortalDatos>()
  const [error, fallar] = useState('')
  const revision = useRef(0)
  const refrescar = useCallback(async (evento?: number | 'todos') => {
    const id = ++revision.current
    try {
      const d = await (evento ? leerAviso(csrf,evento) : obtenerPortal())
      if (id === revision.current) { actualizar(d); fallar('') }
    } catch(e) { if (id === revision.current) fallar(mensajeDeError(e)) }
  }, [csrf])
  useEffect(() => {
    const consultar = () => { if (!document.hidden) void refrescar() }
    consultar()
    const timer = window.setInterval(consultar, 30000)
    window.addEventListener('focus',consultar)
    return () => { clearInterval(timer); window.removeEventListener('focus',consultar) }
  }, [refrescar])
  const ir = useCallback((pagina: Vista, codigo = '', filtro = '') => {
    abrir(codigo)
    filtrar(filtro)
    seleccionar(pagina)
    document.getElementById('contenido')?.focus({preventScroll:true})
    window.scrollTo(0,0)
    void refrescar()
  },[refrescar])
  const opciones: Vista[] = admin ? ['inicio','bandeja'] : ['inicio','nueva','seguimiento','archivos','perfil']
  if (datos?.perfiles) opciones.push('perfiles')
  if (datos?.catalogo) opciones.push('catalogo')
  opciones.push('avisos')
  const avisos = datos?.avisos ?? []
  const sinLeer = avisos.filter(a => !a.leido).length
  function actividad(items: Aviso[]) {
    return <div className="actividad">{items.length ? items.map(a =>
      <button key={a.id} className="fila-portal" onClick={() => {
        ir(admin ? 'bandeja' : 'seguimiento', a.codigo)
        if (!a.leido) void refrescar(a.id)
      }}>
        <span>{!a.leido && <span className="novedad">Nueva</span>}{a.tramite}
          <small>{fecha.format(new Date(a.fecha))} · {a.codigo.slice(0,8)}</small>
        </span>
        <span>{a.estado}</span><ArrowRight aria-hidden="true" />
      </button>) : <p className="ayuda">No hay notificaciones disponibles.</p>}</div>
  }
  return <>
    <nav className="menu-portal" aria-label="Principal">{opciones.map(k => {
      const [Icono,nombre] = secciones[k]
      return <button type="button" className="con-icono" key={k} aria-current={k === vista ? 'page' : undefined}
        onClick={() => ir(k)}><Icono aria-hidden="true" />{nombre}
        {k === 'avisos' && sinLeer > 0 && <span className="cantidad">{sinLeer}</span>}</button>
    })}</nav>
    {error && <p role="alert" className="error">{error}</p>}
    {vista === 'avisos' && <>
      <Encabezado area="Actividad reciente" titulo="Notificaciones">
        {sinLeer > 0 && <button className="secundario" onClick={() => refrescar('todos')}>Marcar todas como leídas</button>}
      </Encabezado>
      <section className="panel">{actividad(avisos)}</section>
    </>}
    {!admin && <MesaTramites vista={vista} ir={ir} destino={destino} csrf={csrf} />}
    {admin && vista === 'inicio' && <>
      <Encabezado area="Mesa de trámites" titulo="Resumen de atención">
        <button className="con-icono" onClick={() => ir('bandeja')}>Abrir bandeja <ArrowRight aria-hidden="true" /></button>
      </Encabezado>
      <div className="totales">{filtros.map(([codigo,label]) =>
        <button key={codigo} onClick={() => ir('bandeja','',codigo)}>
          <strong>{datos ? datos.totales[codigo] ?? 0 : '…'}</strong>
          <span className={'estado estado-'+codigo}>{label}</span>
        </button>)}</div>
      <section className="panel"><h2>Entradas recientes</h2>{actividad(avisos.slice(0,6))}</section>
    </>}
    {admin && vista === 'bandeja' && <PanelRevision key={destino+estado} csrf={csrf} destino={destino} filtro={estado} refrescar={refrescar} />}
    {vista === 'perfiles' && datos?.perfiles && <Perfiles csrf={csrf} />}
    {vista === 'catalogo' && datos?.catalogo && <Catalogo csrf={csrf} />}
  </>
}
