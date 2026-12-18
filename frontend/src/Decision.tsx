import { useEffect, useRef } from 'react'
import { Check, MessageSquare, ScanText, X } from 'lucide-react'
import type { Analisis, ExpedienteRevision } from './api'

type Decision = 'aprobar' | 'observar'

function pendientes(analisis?: Analisis) {
  return (analisis?.hallazgos ?? []).filter(h => h.estado !== 'encontrado').map(h => {
    const documento = h.requisito === 'solicitud' ? 'la solicitud' : 'el comprobante de pago'
    return h.estado === 'no_corresponde'
      ? 'Reemplaza ' + documento + ' por el documento correspondiente a este trámite.'
      : 'Adjunta ' + documento + ' en una versión legible.'
  })
}

export default function DecisionExpediente({ datos, accion, ocupado, error, observacion, cambiar, cerrar, guardar }: {
  datos: ExpedienteRevision
  accion: Decision
  ocupado: boolean
  error: string
  observacion: string
  cambiar: (valor: string) => void
  cerrar: () => void
  guardar: (accion: Decision) => void
}) {
  const ventana = useRef<HTMLDialogElement>(null)
  const campo = useRef<HTMLTextAreaElement>(null)
  const aprobar = accion === 'aprobar'
  const ultimo = [...datos.historial].reverse().find(evento => evento.adjunto)?.adjunto
  const hallazgos = pendientes(ultimo?.analisis?.analisis)
  const avisos = [...(ultimo?.pago?.avisos ?? []), ...hallazgos]
  const emite = ['constancia-de-estudios-demo', 'constancia-matricula'].includes(datos.tramite_clave)

  useEffect(() => {
    const dialogo = ventana.current!
    dialogo.showModal()
    campo.current?.focus()
    return () => dialogo.close()
  }, [])

  return (
    <dialog ref={ventana} className="decision" aria-labelledby="titulo-decision"
      onCancel={evento => { evento.preventDefault(); if (!ocupado) cerrar() }}>
      <form onSubmit={evento => { evento.preventDefault(); if (!ocupado) guardar(accion) }}>
        <div className="encabezado-expediente">
          <h2 id="titulo-decision">{aprobar ? 'Confirmar aprobación' : 'Solicitar corrección'}</h2>
          <button type="button" className="secundario con-icono" aria-label="Cerrar" disabled={ocupado} onClick={cerrar}><X aria-hidden="true" /></button>
        </div>
        <div className="resumen-decision">
          <strong>{datos.tramite}</strong>
          <p>{datos.titular} · {datos.codigo.slice(0, 8)}</p>
          <p className="ayuda">{ultimo?.nombre ?? (datos.historial.some(e => e.ficha) ? 'Ficha de matrícula' : 'Sin archivo adjunto')}</p>
        </div>
        {avisos.length > 0 && <div className="observacion">
          <strong>Puntos pendientes del último PDF</strong>
          <p>{avisos.join(' ')}</p>
        </div>}
        {aprobar ? <p>La aprobación cerrará el expediente. {emite && 'El estudiante podrá descargar una constancia de prueba sin validez oficial.'}</p> : <>
          <label htmlFor="observacion">¿Qué debe corregir el estudiante?</label>
          {avisos.length > 0 && !observacion && <button className="secundario con-icono" type="button" onClick={() => {
            cambiar(avisos.join(' ').slice(0,500))
            campo.current?.focus()
          }}><ScanText aria-hidden="true" /> {hallazgos.length ? 'Usar borrador basado en IA' : 'Usar borrador de revisión'}</button>}
          <textarea ref={campo} id="observacion" rows={4} required maxLength={500} value={observacion}
            disabled={ocupado} onChange={evento => cambiar(evento.target.value)} />
          <small className="ayuda">{observacion.length}/500 · El estudiante leerá este mensaje.</small>
        </>}
        {error && <p role="alert" className="error">{error}</p>}
        <div className="acciones">
          <button type="button" className="secundario" disabled={ocupado} onClick={cerrar}>Cancelar</button>
          <button className={aprobar ? 'con-icono aprobar' : 'con-icono observar'} disabled={ocupado || (!aprobar && !observacion.trim())}>
            {aprobar ? <Check aria-hidden="true" /> : <MessageSquare aria-hidden="true" />}
            {ocupado ? 'Guardando…' : aprobar ? (emite ? 'Aprobar y emitir' : 'Aprobar') : 'Enviar observación'}
          </button>
        </div>
      </form>
    </dialog>
  )
}
