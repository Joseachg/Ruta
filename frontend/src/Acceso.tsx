import { useState } from 'react'
import type { FormEvent } from 'react'
import { iniciarSesion, mensajeDeError } from './api'
import type { Sesion } from './api'

export default function Acceso({ sesion, alIniciar }: {
  sesion: Sesion
  alIniciar: (sesion: Sesion) => void
}) {
  const [ocupado, setOcupado] = useState(false)
  const [error, setError] = useState('')

  async function ingresar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const datos = new FormData(evento.currentTarget)
    setOcupado(true)
    setError('')
    try {
      alIniciar(await iniciarSesion(sesion.csrf, String(datos.get('usuario')), String(datos.get('clave'))))
    } catch (error) {
      setError(mensajeDeError(error))
    } finally {
      setOcupado(false)
    }
  }

  return (
    <div className="inicio">
      <div>
        <div className="subtitulo">Trámites universitarios</div>
        <h1>Solicita y sigue tu constancia de estudios.</h1>
        <p>Envía una solicitud de práctica y revisa cómo avanza con tu código de seguimiento.</p>
      </div>
      <form className="panel formulario" onSubmit={ingresar}>
        <h2>Iniciar sesión</h2>
        <label htmlFor="usuario">Usuario</label>
        <input id="usuario" name="usuario" autoComplete="username" required maxLength={150} />
        <label htmlFor="clave">Contraseña</label>
        <input id="clave" name="clave" type="password" autoComplete="current-password" required />
        {error && <p role="alert" className="error">{error}</p>}
        <button disabled={ocupado}>{ocupado ? 'Ingresando…' : 'Ingresar'}</button>
      </form>
    </div>
  )
}
