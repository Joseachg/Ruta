import { useState } from 'react'
import type { FormEvent } from 'react'
import { Compass } from 'lucide-react'
import { clasificar, consultarGuia, ESTUDIOS, MATRICULA, mensajeDeError } from './api'
import type { Clasificacion, Guia, Tramite } from './api'
import AyudaContextual from './AyudaContextual'

export function Asistente({ seleccionado, catalogo, alConfirmar }: {
  seleccionado: string
  catalogo: Tramite[]
  alConfirmar: (clave: string) => void
}) {
  const [guia, mostrarGuia] = useState<Guia>()
  const actual = catalogo.find(t => t.clave === seleccionado)
  const [descripcion, setDescripcion] = useState('')
  const [ocupado, setOcupado] = useState(false)
  const [resultado, setResultado] = useState<Clasificacion | null>(null)
  const [error, setError] = useState('')

  async function orientar(pregunta: string, clave = seleccionado) {
    const tipo = catalogo.find(t => t.clave === clave)
    setOcupado(true)
    setError('')
    setResultado(null)
    mostrarGuia(undefined)
    try {
      const dato = await consultarGuia(clave, pregunta)
      if (tipo && dato.resultado === 'orientacion') {
        if (dato.tema === 'costo') dato.respuesta = 'Tarifa del portal: S/ ' + Number(tipo.tarifa).toFixed(2).replace('.', ',') +
          (tipo.clave === 'convalidacion-de-cursos-demo' ? ' por crédito.' : '.') + ' Confirma el importe con Caja antes de pagar.'
        if (dato.tema === 'plazo') dato.respuesta = 'Plazo del portal: ' + tipo.plazo + (tipo.plazo === 1 ? ' día hábil.' : ' días hábiles.')
        if (dato.tema === 'codigo_pago') dato.respuesta = tipo.codigo_pago ? 'Código del portal: ' + tipo.codigo_pago : 'Confirma el código con Caja.'
        if (dato.tema === 'requisitos') dato.respuesta = tipo.requisitos.join(' ')
      }
      if (dato.resultado === 'orientacion' && clave !== seleccionado) {
        dato.respuesta = tipo ? tipo.nombre + ' · ' + dato.respuesta
          : 'Este trámite no está habilitado en el portal. ' + dato.respuesta
      }
      mostrarGuia(dato)
    } catch (e) { setError(mensajeDeError(e)) } finally { setOcupado(false) }
  }

  async function sugerir(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    if (!descripcion.trim() || ocupado) return
    mostrarGuia(undefined)
    const texto = descripcion.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase()
    if (/bachiller|titulo profesional|sunedu/.test(texto)) {
      setResultado(null)
      setError('')
      mostrarGuia({ resultado:'variante', tema:'grado', respuesta:'Para grado o título hay una constancia específica. Requiere solicitud y comprobante. Consulta con Servicios Académicos antes de elegir la constancia semestral.',
        fuentes:[{titulo:'TUPA · ficha de grado y título', url:'https://cdn.www.gob.pe/uploads/document/file/10260369/8338331-tupa-modificada-2026.pdf?v=1783366203#page=307'}] })
      return
    }
    if (/\bbeca(s)?\b|pronabec/.test(texto) && !/constancia de (estudios|matricula)/.test(texto)) {
      setError('')
      setResultado({ resultado:'aclaracion', mensaje:'¿Qué pide la convocatoria de la beca?', tramite:null })
      return
    }
    if (/cuanto|costo|plazo|requisitos|codigo de pago|que necesito|donde/.test(texto)) {
      const clave = texto.includes('constancia de matricula') ? MATRICULA
        : texto.includes('constancia de estudios') ? ESTUDIOS
        : texto.includes('convalidacion') ? 'convalidacion-de-cursos-demo' : seleccionado
      return orientar(descripcion.trim(), clave)
    }
    setOcupado(true)
    setResultado(null)
    setError('')
    try {
      setResultado(await clasificar(descripcion.trim(), catalogo.slice(0, 20)))
    } catch (error) {
      setError(mensajeDeError(error) + ' Puedes elegir el trámite en el formulario.')
    } finally {
      setOcupado(false)
    }
  }

  return (
    <aside className="panel orientador" aria-labelledby="titulo-asistente">
      <p className="subtitulo">Orientación con IA</p>
      <AyudaContextual asunto="orientación" titulo={
        <h2 id="titulo-asistente" tabIndex={-1} className="con-icono"><Compass aria-hidden="true" /> ¿Qué trámite necesitas?</h2>
      }>
        Describe el documento que necesitas. Por ejemplo: «Necesito acreditar que estudio en la universidad». Puedes confirmar la sugerencia o elegir el trámite en el formulario.
      </AyudaContextual>
      <form className="formulario" onSubmit={sugerir}>
        <label htmlFor="descripcion">Describe lo que necesitas</label>
        <textarea placeholder="Ej. Necesito acreditar que estoy estudiando" id="descripcion" value={descripcion}
          rows={3} maxLength={500} disabled={ocupado} required onChange={(evento) => {
            mostrarGuia(undefined)
            setDescripcion(evento.target.value)
            setResultado(null)
            setError('')
          }} />
        <button type="submit" className="secundario" disabled={ocupado || !descripcion.trim() || catalogo.length === 0}>
          {ocupado ? 'Consultando…' : 'Consultar'}
        </button>
      </form>
      {actual && <div className="temas">
        <strong>{actual.nombre}</strong>
        {['Costo','Requisitos','Plazo','Canal de atención','Código de pago'].map(q =>
          <button key={q} type="button" disabled={ocupado} className="enlace" onClick={() => orientar(q)}>{q}</button>)}
      </div>}
      {guia && <div className="respuesta">
        <p role="status">{guia.respuesta}</p>
        {guia.fuentes.map(f => <a key={f.url} href={f.url} className="documento" target="_blank" rel="noreferrer">
          {f.titulo.startsWith('TUPA') ? 'Consultar ficha del TUPA' : f.titulo}
        </a>)}
      </div>}
      {error && <p role="alert" className="error">{error}</p>}
      {resultado && (
        <div className="respuesta">
          <p role="status">{resultado.mensaje}</p>
          {resultado.resultado === 'aclaracion' && <>
            {catalogo.filter(t => [ESTUDIOS,MATRICULA].includes(t.clave)).map(t =>
              <button className="secundario" key={t.clave} onClick={() => { alConfirmar(t.clave); setResultado(null) }}>
                {t.clave === ESTUDIOS ? 'Acreditar que estudio' : 'Mostrar cursos matriculados'}
              </button>)}
            <button className="enlace" onClick={() => { setResultado(null); mostrarGuia({tema:'notas',resultado:'variante',fuentes:[],respuesta:'Si piden calificaciones, consulta la constancia de notas con Servicios Académicos. La ficha de matrícula no acredita notas.'}) }}>Acreditar mis notas</button>
          </>}
          {resultado.tramite && <button type="button" onClick={() => {
            if (resultado.tramite) alConfirmar(resultado.tramite.clave)
            setResultado(null)
          }}>Usar este trámite</button>}
        </div>
      )}
    </aside>
  )
}
