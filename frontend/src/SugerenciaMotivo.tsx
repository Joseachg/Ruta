import { useEffect, useState } from 'react'
import { Lightbulb } from 'lucide-react'
import { clasificar } from './api'
import type { Clasificacion, Tramite } from './api'

export default function SugerenciaMotivo({ motivo, catalogo, tramite, activo, alElegir }: {
  motivo: string; catalogo: Tramite[]; tramite: string; activo: boolean; alElegir: (clave: string) => void
}) {
  const texto = motivo.trim()
  const [consulta, setConsulta] = useState<{ texto: string; dato: Clasificacion | null } | null>(null)

  useEffect(() => {
    if (!activo || texto.length < 16 || !catalogo.length) return
    const control = new AbortController()
    const espera = window.setTimeout(async () => {
      try {
        const dato = await clasificar(texto, catalogo.slice(0, 20), control.signal)
        if (!control.signal.aborted) setConsulta({ texto, dato })
      } catch {
        if (!control.signal.aborted) setConsulta({ texto, dato: null })
      }
    }, 850)
    return () => { clearTimeout(espera); control.abort() }
  }, [activo, catalogo, texto])

  const dato = consulta?.texto === texto ? consulta.dato : undefined
  const alternativa = dato?.tramite && dato.tramite.clave !== tramite ? dato.tramite : null
  const mensaje = dato === null ? 'Las sugerencias no están disponibles. Puedes continuar.'
    : alternativa ? 'El motivo parece corresponder a «' + alternativa.nombre + '».'
    : dato?.resultado === 'fuera_del_catalogo' ? 'La IA no encontró un trámite habilitado para ese motivo. Revisa las opciones del catálogo.'
    : dato?.resultado === 'aclaracion' ? 'Aclara qué documento necesitas y para qué lo usarás.' : ''

  return <div aria-live="polite">{activo && mensaje && (
    <div className="aviso-sugerencia">
      <p className="con-icono"><Lightbulb aria-hidden="true" /> <span>{mensaje}</span></p>
      {alternativa && <button type="button" className="enlace" onClick={() => alElegir(alternativa.clave)}>
        Elegir {alternativa.nombre}
      </button>}
    </div>
  )}</div>
}
