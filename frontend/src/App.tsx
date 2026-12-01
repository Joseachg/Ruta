import { useEffect, useState } from 'react'
import Acceso from './Acceso'
import MesaTramites from './MesaTramites'
import { cerrarSesion, mensajeDeError, obtenerSesion } from './api'
import type { Sesion } from './api'

export default function App() {
  const [sesion, setSesion] = useState<Sesion | null>(null)
  const [error, setError] = useState('')
  const [saliendo, setSaliendo] = useState(false)

  useEffect(() => {
    obtenerSesion().then(setSesion).catch((error: unknown) => setError(mensajeDeError(error)))
  }, [])

  async function salir() {
    if (!sesion) return
    setError('')
    setSaliendo(true)
    try {
      setSesion(await cerrarSesion(sesion.csrf))
    } catch (error) {
      setError(mensajeDeError(error))
    } finally {
      setSaliendo(false)
    }
  }

  return (
    <>
      <header className="cabecera">
        <div className="contenedor barra">
          <a className="marca" href="/" aria-label="RUTA, inicio"><span>R</span>RUTA</a>
          {sesion?.usuario && (
            <div className="cuenta">
              <span>{sesion.usuario}</span>
              <button className="secundario" type="button" onClick={salir} disabled={saliendo}>
                {saliendo ? 'Cerrando…' : 'Cerrar sesión'}
              </button>
            </div>
          )}
        </div>
      </header>
      <main className="contenedor">
        {error && <p role="alert" className="error">{error}</p>}
        {sesion ? (
          sesion.usuario
            ? <MesaTramites csrf={sesion.csrf} />
            : <Acceso sesion={sesion} alIniciar={setSesion} />
        ) : !error && <p role="status">Conectando con RUTA…</p>}
      </main>
    </>
  )
}
