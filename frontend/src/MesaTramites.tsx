import { useCallback, useEffect, useState } from 'react'
import { mensajeDeError, obtenerCatalogo, obtenerSolicitudes } from './api'
import type { Solicitud, Tramite } from './api'
import NuevaSolicitud from './NuevaSolicitud'
import Seguimiento from './Seguimiento'
import { Asistente } from './Orientacion'

export default function MesaTramites({ csrf }: { csrf: string }) {
  const [catalogo, setCatalogo] = useState<Tramite[]>([])
  const [solicitudes, setSolicitudes] = useState<Solicitud[]>([])
  const [codigo, setCodigo] = useState('')
  const [tramite, setTramite] = useState('')
  const [cargando, setCargando] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let activo = true
    Promise.all([obtenerCatalogo(), obtenerSolicitudes()])
      .then(([tipos, propias]) => {
        if (!activo) return
        setCatalogo(tipos)
        setTramite(tipos.find((item) => item.clave === 'constancia-de-estudios-demo')?.clave ?? tipos[0]?.clave ?? '')
        setSolicitudes(propias)
        setCodigo(propias[0]?.codigo ?? '')
      })
      .catch((error: unknown) => { if (activo) setError(mensajeDeError(error)) })
      .finally(() => { if (activo) setCargando(false) })
    return () => { activo = false }
  }, [])

  function alEnviar(solicitud: Solicitud) {
    setSolicitudes((actuales) => [solicitud, ...actuales.filter((item) => item.codigo !== solicitud.codigo)])
    setCodigo(solicitud.codigo)
  }

  const alActualizar = useCallback((solicitud: Solicitud) => {
    setSolicitudes((actuales) => actuales.map((item) =>
      item.codigo === solicitud.codigo && solicitud.historial.length >= item.historial.length ? solicitud : item
    ))
  }, [])

  if (cargando) return <p role="status">Cargando tus trámites…</p>
  if (error) return <p role="alert" className="error">{error} Recarga la página para reintentar.</p>

  return (
    <>
      <h1>Mis trámites</h1>
      <p className="introduccion">Prepara una solicitud de prueba y consulta el avance de tu expediente.</p>
      <div className="espacio">
        <div className="columna">
          <Asistente catalogo={catalogo} alConfirmar={(clave) => {
            setTramite(clave)
            document.getElementById('tramite')?.focus()
          }} />
          <NuevaSolicitud csrf={csrf} catalogo={catalogo} tramite={tramite} alCambiar={setTramite} alEnviar={alEnviar} />
        </div>
        <Seguimiento csrf={csrf} solicitudes={solicitudes} codigo={codigo}
          alSeleccionar={setCodigo} alActualizar={alActualizar} />
      </div>
    </>
  )
}
