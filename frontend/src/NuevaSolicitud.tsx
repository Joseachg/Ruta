import { useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { enviarSolicitud, errorDePdf, mensajeDeError } from './api'
import type { Solicitud, Tramite } from './api'
import { Requisitos } from './Orientacion'

export default function NuevaSolicitud({ csrf, catalogo, tramite, alCambiar, alEnviar }: {
  csrf: string
  catalogo: Tramite[]
  tramite: string
  alCambiar: (clave: string) => void
  alEnviar: (solicitud: Solicitud) => void
}) {
  const [motivo, setMotivo] = useState('')
  const [confirmado, setConfirmado] = useState(false)
  const [ocupado, setOcupado] = useState(false)
  const [error, setError] = useState('')
  const [aviso, setAviso] = useState('')
  const intento = useRef<{ tramite: string; motivo: string; archivo: File; id: string } | null>(null)
  const archivoInput = useRef<HTMLInputElement>(null)
  const tipo = catalogo.find((item) => item.clave === tramite)

  async function registrar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    if (!confirmado || ocupado) return
    setAviso('')
    const archivo = archivoInput.current?.files?.[0]
    const texto = motivo.trim()
    if (!tipo || !texto || !archivo) {
      setError('Selecciona un trámite, escribe el motivo y adjunta un PDF.')
      return
    }
    const errorPdf = errorDePdf(archivo)
    if (errorPdf) {
      setError(errorPdf)
      return
    }
    if (intento.current?.tramite !== tramite || intento.current?.motivo !== texto || intento.current?.archivo !== archivo) {
      intento.current = { tramite, motivo: texto, archivo, id: crypto.randomUUID() }
    }

    setOcupado(true)
    setError('')
    try {
      alEnviar(await enviarSolicitud(csrf, tramite, texto, intento.current.id, archivo))
      setMotivo('')
      setConfirmado(false)
      if (archivoInput.current) archivoInput.current.value = ''
      setAviso('Solicitud enviada. Tu código aparece en Seguimiento.')
      intento.current = null
    } catch (error) {
      setError(mensajeDeError(error))
    } finally {
      setOcupado(false)
    }
  }

  return (
    <form className="panel formulario" onSubmit={registrar}>
      <h2>Nueva solicitud</h2>
      {tipo ? (
        <>
          <label htmlFor="tramite">Trámite</label>
          <select id="tramite" value={tramite} onChange={(evento) => alCambiar(evento.target.value)} disabled={ocupado}>
            {catalogo.map((item) => <option key={item.clave} value={item.clave}>{item.nombre}</option>)}
          </select>
          <Requisitos key={tipo.clave} tramite={tipo} />
          <label htmlFor="motivo">Motivo de la solicitud</label>
          <textarea id="motivo" value={motivo} onChange={(evento) => setMotivo(evento.target.value)}
            rows={4} maxLength={500} disabled={ocupado} required />
          <label htmlFor="adjunto">Documento de respaldo (PDF)</label>
          <input id="adjunto" type="file" accept=".pdf,application/pdf" ref={archivoInput}
            aria-describedby="ayuda-adjunto" disabled={ocupado} required />
          <p id="ayuda-adjunto" className="ayuda">Hasta 5 MB. Usa un documento ficticio para esta demo.</p>
          <label className="confirmacion">
            <input type="checkbox" checked={confirmado} onChange={(evento) => setConfirmado(evento.target.checked)} disabled={ocupado} required />
            Confirmo el envío de esta solicitud de prueba.
          </label>
          <button disabled={ocupado || !confirmado}>{ocupado ? 'Enviando…' : 'Enviar solicitud'}</button>
          {error && <p role="alert" className="error">{error}</p>}
          <p role="status" className="exito">{aviso}</p>
        </>
      ) : <p>El catálogo todavía no tiene trámites disponibles.</p>}
    </form>
  )
}
