import { useState } from 'react'
import type { FormEvent } from 'react'
import { clasificar, mensajeDeError, orientar } from './api'
import type { Clasificacion, Orientacion, Tramite } from './api'

export function Asistente({ catalogo, alConfirmar }: {
  catalogo: Tramite[]
  alConfirmar: (clave: string) => void
}) {
  const [descripcion, setDescripcion] = useState('')
  const [ocupado, setOcupado] = useState(false)
  const [resultado, setResultado] = useState<Clasificacion | null>(null)
  const [error, setError] = useState('')

  async function sugerir(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    if (!descripcion.trim() || ocupado) return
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
      <h2 id="titulo-asistente">¿Qué trámite necesitas?</h2>
      <form className="formulario" onSubmit={sugerir}>
        <label htmlFor="descripcion">Describe lo que necesitas</label>
        <textarea id="descripcion" value={descripcion} placeholder="Necesito acreditar que estudio en la universidad"
          rows={3} maxLength={500} disabled={ocupado} required onChange={(evento) => {
            setDescripcion(evento.target.value)
            setResultado(null)
            setError('')
          }} />
        <button type="submit" className="secundario" disabled={ocupado || !descripcion.trim() || catalogo.length === 0}>
          {ocupado ? 'Buscando…' : 'Sugerir trámite'}
        </button>
      </form>
      {error && <p role="alert" className="error">{error}</p>}
      {resultado && (
        <div className="respuesta">
          <p role="status">{resultado.mensaje}</p>
          {resultado.tramite && <button type="button" onClick={() => {
            if (resultado.tramite) alConfirmar(resultado.tramite.clave)
            setResultado(null)
          }}>Usar este trámite</button>}
        </div>
      )}
    </aside>
  )
}

export function Requisitos({ tramite }: { tramite: Tramite }) {
  const [resultado, setResultado] = useState<Orientacion | null>(null)
  const [ocupado, setOcupado] = useState(false)
  const [error, setError] = useState('')

  async function consultar() {
    setOcupado(true)
    setResultado(null)
    setError('')
    try {
      setResultado(await orientar(tramite.clave, '¿Qué necesito para solicitarla?'))
    } catch (error) {
      setError(mensajeDeError(error) + ' Puedes seguir preparando la solicitud.')
    } finally {
      setOcupado(false)
    }
  }

  return (
    <div className="requisitos">
      <p className="ayuda">{tramite.indicaciones}</p>
      <button type="button" className="enlace" disabled={ocupado} onClick={consultar}>
        {ocupado ? 'Consultando…' : 'Consultar requisitos oficiales'}
      </button>
      {error && <p role="alert" className="error">{error}</p>}
      {resultado && (
        <div className="respuesta" aria-live="polite">
          <p>{resultado.respuesta}</p>
          {resultado.fuentes.length > 0 && <ul className="fuentes">
            {resultado.fuentes.map((fuente) => (
              <li key={fuente.url}>
                <a href={fuente.url} target="_blank" rel="noopener noreferrer">{fuente.titulo}</a>
                <small>{fuente.ubicacion}</small>
              </li>
            ))}
          </ul>}
        </div>
      )}
    </div>
  )
}
