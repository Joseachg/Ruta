import { useEffect, useState } from 'react'
import { Plus, Save, Trash2 } from 'lucide-react'
import { guardarFicha, guardarTipo, listarTipos, mensajeDeError, obtenerAlumnos } from './api'
import type { Alumno, Ficha, TipoGestion } from './api'
import { Encabezado } from './ElementosTramite'

export function FichaAcademica({ ficha }: { ficha: Ficha | null }) {
  if (!ficha) return <p className="observacion">La oficina académica aún debe registrar tu matrícula.</p>
  return <section className="ficha">
    <p className="subtitulo">Semestre {ficha.semestre}</p>
    <h2>{ficha.nombres}</h2>
    <p>{ficha.codigo} · {ficha.carrera}</p>
    <table>
      <caption>Asignaturas matriculadas</caption>
      <thead><tr><th>Código</th><th>Asignatura</th><th>Cat.</th><th>Créd.</th></tr></thead>
      <tbody>{ficha.cursos.map(c => <tr key={c.codigo}><td>{c.codigo}</td><td>{c.nombre}</td><td>{c.categoria}</td><td>{c.creditos}</td></tr>)}</tbody>
      <tfoot><tr><th colSpan={3}>Total de créditos</th><td>{ficha.cursos.reduce((n,c) => n + c.creditos, 0)}</td></tr></tfoot>
    </table>
  </section>
}

const curso = { codigo: '', nombre: '', categoria: '', creditos: 1 }
const vacia: Ficha = { nombres: '', codigo: '', semestre: '', carrera: '', cursos: [curso] }

function Editor({ alumno, csrf, guardado }: { alumno: Alumno; csrf: string; guardado: (ficha: Ficha) => void }) {
  const [ficha, editar] = useState(alumno.ficha ?? vacia)
  const [estado, indicar] = useState('')
  const [error, fallar] = useState('')
  const ocupado = estado === 'Guardando…'
  return <form className="panel formulario" onChange={() => { indicar(''); fallar('') }} onSubmit={async e => {
    e.preventDefault()
    indicar('Guardando…')
    fallar('')
    try {
      const resultado = await guardarFicha(csrf, alumno.id, ficha)
      guardado(resultado)
      editar(resultado)
      indicar('Ficha guardada. Los expedientes anteriores conservan sus datos.')
    } catch (error) { fallar(mensajeDeError(error)); indicar('') }
  }}>
    <fieldset disabled={ocupado} className="campos-perfil">
      {([['nombres','Apellidos y nombres',80],['codigo','Código de estudiante',20],['carrera','Carrera profesional',90],['semestre','Semestre',6]] as const).map(([k,label,max]) =>
        <label key={k}>{label}<input required value={ficha[k]} maxLength={max} placeholder={k === 'semestre' ? '2026-2' : undefined}
          pattern={k === 'semestre' ? '[0-9]{4}-[0-9]' : undefined} onChange={e => editar({...ficha, [k]: e.target.value})}/></label>)}
    </fieldset>
    <h3>Asignaturas · {ficha.cursos.reduce((n,c) => n + c.creditos, 0)} créditos</h3>
    {ficha.cursos.map((c,i) => <fieldset className="curso" key={i} disabled={ocupado}>
      <legend className="solo-lector">Asignatura {i+1}</legend>
      {([['codigo','Código',15],['nombre','Asignatura',85],['categoria','Categoría',10],['creditos','Créditos',2]] as const).map(([k,label,max]) =>
        <label key={k}>{label}<input required type={k === 'creditos' ? 'number' : 'text'} min={1} max={30} maxLength={max}
          value={c[k] || ''} onChange={e => editar({...ficha, cursos: ficha.cursos.map((item,j) =>
            i === j ? {...item, [k]: k === 'creditos' ? Number(e.target.value) : e.target.value} : item)})}/></label>)}
      <button aria-label={'Quitar asignatura ' + (i+1)} disabled={ficha.cursos.length === 1} className="secundario con-icono" type="button"
        onClick={() => editar({...ficha, cursos: ficha.cursos.filter((_,j) => i !== j)})}><Trash2 aria-hidden="true" /></button>
    </fieldset>)}
    <div className="acciones">
      <button type="button" className="secundario con-icono" disabled={ocupado || ficha.cursos.length >= 20}
        onClick={() => editar({...ficha,cursos:[...ficha.cursos,curso]})}><Plus aria-hidden="true" /> Añadir curso</button>
      <button className="con-icono" disabled={ocupado}><Save aria-hidden="true" /> Guardar ficha</button>
    </div>
    <p role="status" className="exito">{estado}</p>{error && <p role="alert" className="error">{error}</p>}
  </form>
}

export function Perfiles({ csrf }: { csrf: string }) {
  const [alumnos, lista] = useState<Alumno[]>([])
  const [id, elegir] = useState(0)
  const [error, fallar] = useState('')
  useEffect(() => { obtenerAlumnos().then(datos => {
    lista(datos)
    elegir(datos[0]?.id ?? 0)
    if (!datos.length) fallar('No hay estudiantes registrados.')
  }).catch(e => fallar(mensajeDeError(e))) }, [])
  const alumno = alumnos.find(a => a.id === id)
  return <>
    <Encabezado area="Administración" titulo="Perfiles académicos" />
    {error ? <p role="alert">{error}</p> : alumno ? <div className="gestion">
      <label>Estudiante<select value={id} onChange={e => elegir(Number(e.target.value))}>
        {alumnos.map(a => <option key={a.id} value={a.id}>{a.usuario} · {a.ficha?.codigo ?? 'Sin ficha'}</option>)}
      </select></label>
      <Editor key={id} alumno={alumno} csrf={csrf} guardado={ficha => lista(actual => actual.map(a => a.id === id ? {...a, ficha} : a))} />
    </div> : <p role="status">Cargando…</p>}
  </>
}

export function Catalogo({ csrf }: { csrf: string }) {
  const [tipos, lista] = useState<TipoGestion[]>([])
  const [tipo, elegir] = useState<TipoGestion>()
  const [mensaje, indicar] = useState('')
  const [error, fallar] = useState('')
  const [ocupado, bloquear] = useState(false)
  useEffect(() => { listarTipos().then(datos => { lista(datos); elegir(datos[0]) }).catch(e => fallar(mensajeDeError(e))) }, [])
  return <>
    <Encabezado area="Administración" titulo="Catálogo de trámites" />
    {tipo && <div className="gestion">
      <div className="lista-tipos">{tipos.map(t => <button key={t.clave} className="secundario" disabled={ocupado}
        aria-pressed={t.clave === tipo.clave} onClick={() => { elegir(t); indicar(''); fallar('') }}>{t.nombre}
        <small>{t.activo ? 'Disponible' : 'Pausado'}</small></button>)}</div>
      <form className="panel formulario" onChange={() => indicar('')} onSubmit={async e => {
        e.preventDefault()
        bloquear(true)
        fallar('')
        try {
          const resultado = await guardarTipo(csrf,tipo)
          lista(resultado)
          elegir(resultado.find(t => t.clave === tipo.clave))
          indicar('Catálogo actualizado.')
        } catch(e) { fallar(mensajeDeError(e)) } finally { bloquear(false) }
      }}>
        <h2>{tipo.nombre}</h2>
        <label><input type="checkbox" checked={tipo.activo} disabled={ocupado} onChange={e => elegir({...tipo,activo:e.target.checked})}/> Aceptar nuevas solicitudes</label>
        <div className="campos-perfil">
          <label>Tarifa en soles{tipo.clave === 'convalidacion-de-cursos-demo' ? ' por crédito' : ''}
            <input required disabled={ocupado} type="number" min="0" max="999999.99" step="0.01" value={tipo.tarifa}
              onChange={e => elegir({...tipo, tarifa:e.target.value})} /></label>
          <label>Días hábiles<input required type="number" min="1" max="365" disabled={ocupado}
            value={tipo.plazo || ''} onChange={e => elegir({...tipo,plazo:Number(e.target.value)})} /></label>
          <label>Código de pago<input inputMode="numeric" pattern="[0-9]{1,12}" placeholder="Sin confirmar" disabled={ocupado}
            value={tipo.codigo_pago} onChange={e => elegir({...tipo,codigo_pago:e.target.value})} /></label>
        </div>
        <p className="ayuda">Confirma los cambios con Caja. Las tarifas del portal son referenciales y no realizan cobros.</p>
        <label>Indicaciones<textarea disabled={ocupado} maxLength={600} required rows={3} value={tipo.indicaciones} onChange={e => elegir({...tipo,indicaciones:e.target.value})}/></label>
        <label>Requisitos visibles · uno por línea<textarea disabled={ocupado} required rows={5} value={tipo.requisitos.join('\n')} onChange={e => elegir({...tipo,requisitos:e.target.value.split('\n')})}/></label>
        <button disabled={ocupado}>Guardar cambios</button>
        <p className="exito" role="status">{mensaje}</p>
      </form>
    </div>}
    {error && <p className="error" role="alert">{error}</p>}
  </>
}
