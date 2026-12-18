import type { ReactNode } from 'react'

export function Encabezado({ area, titulo, children }: {
  area: string; titulo: string; children?: ReactNode
}) {
  return (
    <header className="encabezado-pagina">
      <p className="subtitulo">{area}</p>
      <h1>{titulo}</h1>
      {children}
    </header>
  )
}

export function Estado({ codigo, nombre }: { codigo: string; nombre: string }) {
  return <span className={'estado estado-' + codigo}>{nombre}</span>
}
