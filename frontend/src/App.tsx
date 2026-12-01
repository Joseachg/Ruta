import { useEffect, useState } from 'react'

const apiBase = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/+$/, '')
type Estado = 'consultando' | 'disponible' | 'indisponible'

const mensajes: Record<Estado, string> = {
  consultando: 'Comprobando la conexión con Trámites…',
  disponible: 'Servicio de Trámites disponible.',
  indisponible: 'El servicio de Trámites no está disponible.',
}

export default function App() {
  const [estado, setEstado] = useState<Estado>('consultando')

  useEffect(() => {
    const controller = new AbortController()

    async function consultarSalud() {
      try {
        const respuesta = await fetch(apiBase + '/api/salud/', {
          signal: controller.signal,
        })
        if (!respuesta.ok) throw new Error('No se pudo consultar Trámites.')
        const datos = await respuesta.json()
        setEstado(datos.estado === 'disponible' ? 'disponible' : 'indisponible')
      } catch {
        if (!controller.signal.aborted) setEstado('indisponible')
      }
    }

    void consultarSalud()
    return () => controller.abort()
  }, [])

  return (
    <main>
      <h1>RUTA</h1>
      <p>Red Unificada de Trámites Asistidos</p>
      <p role="status">{mensajes[estado]}</p>
    </main>
  )
}
