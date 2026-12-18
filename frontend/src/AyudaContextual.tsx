import type { ReactNode } from 'react'
import { CircleHelp } from 'lucide-react'

export default function AyudaContextual({ titulo, asunto, children }: {
  titulo: ReactNode; asunto: string; children: ReactNode
}) {
  return (
    <div className="titulo-con-ayuda">
      {titulo}
      <details name="ayuda-ruta" className="ayuda-contextual" onKeyDown={(evento) => {
        if (evento.key === 'Escape' && evento.currentTarget.open) {
          evento.stopPropagation()
          evento.currentTarget.open = false
          evento.currentTarget.querySelector('summary')?.focus()
        }
      }}>
        <summary aria-label={'Ayuda: ' + asunto}><CircleHelp aria-hidden="true" /></summary>
        <div className="texto-ayuda"><p>{children}</p></div>
      </details>
    </div>
  )
}
