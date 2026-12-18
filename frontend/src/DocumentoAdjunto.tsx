import { useId, useRef, useState } from 'react'
import { Download, Eye, X } from 'lucide-react'
import { descargarAdjunto } from './api'
import type { Adjunto } from './api'
import VistaPDF from './VistaPDF'

export default function DocumentoAdjunto({ adjunto }: { adjunto: Adjunto }) {
  const [abierto, setAbierto] = useState(false)
  const id = useId()
  const dialogo = useRef<HTMLDialogElement>(null)
  const url = descargarAdjunto(adjunto)

  function abrirVista() {
    const ventana = dialogo.current
    if (!ventana || ventana.open) return
    ventana.showModal()
    setAbierto(true)
  }

  return (
    <div className="adjunto">
      <p className="nombre-adjunto">{adjunto.nombre}</p>
      <div className="acciones">
        <button type="button" className="secundario con-icono" aria-haspopup="dialog" aria-controls={id}
          onClick={abrirVista}>
          <Eye aria-hidden="true" /> Ver PDF
        </button>
        <a className="documento con-icono" href={url} aria-label={'Descargar PDF: ' + adjunto.nombre}>
          <Download aria-hidden="true" /> Descargar PDF
        </a>
      </div>
      <dialog id={id} className="dialogo-pdf" ref={dialogo} aria-labelledby={id + '-titulo ' + id + '-archivo'}
        onClose={() => setAbierto(false)}>
        <header className="cabecera-dialogo-pdf">
          <div>
            <h2 id={id + '-titulo'}>Vista previa del PDF</h2>
            <p id={id + '-archivo'} className="ayuda">{adjunto.nombre}</p>
          </div>
          <div className="acciones">
            <button type="button" className="secundario con-icono" onClick={() => dialogo.current?.close()}>
              <X aria-hidden="true" /> Cerrar vista previa
            </button>
            <a className="documento con-icono" href={url} aria-label={'Descargar PDF: ' + adjunto.nombre}>
              <Download aria-hidden="true" /> Descargar PDF
            </a>
          </div>
        </header>
        {abierto && <VistaPDF url={url} nombre={adjunto.nombre} />}
      </dialog>
    </div>
  )
}
