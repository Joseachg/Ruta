import { useEffect, useState } from 'react'
import { LogOut } from 'lucide-react'
import Acceso from './Acceso'
import Portal from './Portal'
import { cerrarSesion, mensajeDeError, obtenerSesion } from './api'
import type { Rol, Sesion } from './api'

export default function App() {
  const [sesion, setSesion] = useState<Sesion | null>(null)
  const [rol, setRol] = useState<Rol>('estudiante')
  const [error, setError] = useState('')
  const [saliendo, setSaliendo] = useState(false)

  useEffect(() => {
    let activa = true
    async function restaurar() {
      const estudiante = await obtenerSesion()
      if (!activa) return
      if (estudiante.usuario) {
        setSesion(estudiante)
        return
      }
      const revisor = await obtenerSesion('revisor')
      if (!activa) return
      setRol(revisor.usuario ? 'revisor' : 'estudiante')
      setSesion(revisor)
    }
    restaurar().catch((error: unknown) => { if (activa) setError(mensajeDeError(error)) })
    return () => { activa = false }
  }, [])

  async function salir() {
    if (!sesion) return
    setError('')
    setSaliendo(true)
    try {
      setSesion(await cerrarSesion(sesion.csrf, rol))
    } catch (error) {
      setError(mensajeDeError(error))
    } finally {
      setSaliendo(false)
    }
  }

  return (
    <>
      <a className="saltar-contenido" href="#contenido">Ir al contenido</a>
      <header className={sesion?.usuario ? 'cabecera' : 'cabecera publica'}>
        <div className="contenedor barra">
          <div className="marca">
            <a href="/" aria-label="RUTA, inicio"><img src="/ruta.svg" alt="" width="40" height="40" />RUTA</a>
          </div>
          {sesion?.usuario && (
            <div className="cuenta">
              <div className="identidad"><strong>{sesion.usuario}</strong>
                <small>{rol === 'revisor' ? 'Revisión' : 'Estudiante'}</small>
              </div>
              <button className="secundario con-icono salir" type="button" aria-label="Cerrar sesión" onClick={salir} disabled={saliendo}>
                <LogOut aria-hidden="true" /><span>{saliendo ? 'Cerrando…' : 'Cerrar sesión'}</span>
              </button>
            </div>
          )}
        </div>
      </header>
      <main id="contenido" className="contenedor" tabIndex={-1}>
        {error && <p role="alert" className="error">{error}</p>}
        {sesion ? (
          sesion.usuario
            ? <Portal csrf={sesion.csrf} rol={rol} />
            : <Acceso sesion={sesion} rol={rol} alCambiarRol={setRol} alIniciar={setSesion} />
        ) : !error && <p role="status">Conectando con RUTA…</p>}
      </main>
    </>
  )
}
