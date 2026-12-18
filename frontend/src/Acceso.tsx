import { useState } from 'react'
import type { FormEvent } from 'react'
import { ArrowRight, ClipboardCheck, Eye, EyeOff, GraduationCap } from 'lucide-react'
import { iniciarSesion, mensajeDeError } from './api'
import type { Rol, Sesion } from './api'
import AyudaContextual from './AyudaContextual'

export default function Acceso({ sesion, rol, alCambiarRol, alIniciar }: {
  sesion: Sesion
  rol: Rol
  alCambiarRol: (rol: Rol) => void
  alIniciar: (sesion: Sesion) => void
}) {
  const [visible, setVisible] = useState(false)
  const [ocupado, setOcupado] = useState(false)
  const [error, setError] = useState('')

  async function ingresar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    const datos = new FormData(evento.currentTarget)
    setOcupado(true)
    setError('')
    try {
      alIniciar(await iniciarSesion(sesion.csrf, String(datos.get('usuario')), String(datos.get('clave')), rol))
    } catch (error) {
      setError(mensajeDeError(error))
    } finally {
      setOcupado(false)
    }
  }

  return (
    <div className="inicio">
      <div className="portada">
        <div className="lema">
          <h1>Trámites<br /><em>universitarios</em></h1>
          <p>Solicita documentos y sigue el avance de tus trámites en un solo lugar.</p>
        </div>
      </div>
      <form className="formulario acceso" onSubmit={ingresar}>
        <p className="subtitulo">Portal universitario</p>
        <AyudaContextual titulo={<h2>Iniciar sesión</h2>} asunto="tipo de acceso">
          Elige Estudiante para solicitar y seguir trámites. Elige Revisor para gestionar expedientes con una cuenta autorizada.
        </AyudaContextual>
        <fieldset className="roles" disabled={ocupado}>
          <legend className="solo-lector">Tipo de acceso</legend>
          <label><input type="radio" name="rol" checked={rol === 'estudiante'} onChange={() => { setError(''); setVisible(false); alCambiarRol('estudiante') }} /><GraduationCap aria-hidden="true" /> Estudiante</label>
          <label><input type="radio" name="rol" checked={rol === 'revisor'} onChange={() => { setError(''); setVisible(false); alCambiarRol('revisor') }} /><ClipboardCheck aria-hidden="true" /> Revisor</label>
        </fieldset>
        <label htmlFor="usuario">Usuario</label>
        <input id="usuario" name="usuario" autoComplete="username" required maxLength={150} disabled={ocupado} />
        <label htmlFor="clave">Contraseña</label>
        <div className="clave">
          <input id="clave" name="clave" type={visible ? 'text' : 'password'} autoComplete="current-password" required disabled={ocupado} />
          <button type="button" aria-label={visible ? 'Ocultar contraseña' : 'Mostrar contraseña'} onClick={() => setVisible(!visible)}>
            {visible ? <EyeOff aria-hidden="true" /> : <Eye aria-hidden="true" />}
          </button>
        </div>
        {error && <p role="alert" className="error">{error}</p>}
        <button className="con-icono" disabled={ocupado}>{ocupado ? 'Ingresando…' : 'Ingresar'} <ArrowRight aria-hidden="true" /></button>
      </form>
    </div>
  )
}
