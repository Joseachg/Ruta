import { useCallback, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { Send } from 'lucide-react'
import { enviarSolicitud, revisarEstructuraPdf, mensajeDeError } from './api'
import { FichaAcademica } from './Academico'
import { ResumenTarifa } from './Pago'
import { MATRICULA, CONVALIDACION } from './api'
import type { Ficha, Solicitud, Tramite } from './api'
import RecursosTramite from './RecursosTramite'
import SugerenciaMotivo from './SugerenciaMotivo'
import { validarAntesDeEnviar } from './camposPlantillaPdf'
import RevisionIA from './RevisionIA'
import AyudaContextual from './AyudaContextual'
import { errorMotivo } from './validarFormulario'

export default function NuevaSolicitud({ csrf, ficha, catalogo, tramite, alCambiar, alEnviar }: {
  ficha: Ficha | null
  csrf: string
  catalogo: Tramite[]
  tramite: string
  alCambiar: (clave: string) => void
  alEnviar: (solicitud: Solicitud) => void
}) {
  const [unidades, ponerUnidades] = useState('')
  const creditos = /^[1-9][0-9]{0,2}$/.test(unidades) ? Number(unidades) : undefined
  const [motivo, setMotivo] = useState('')
  const [enVivo, setEnVivo] = useState(false)
  const [confirmado, setConfirmado] = useState(false)
  const [ocupado, setOcupado] = useState(false)
  const [error, setError] = useState('')
  const [aviso, setAviso] = useState('')
  const [motivoTocado, setMotivoTocado] = useState(false)
  const [intentoValidar, setIntentoValidar] = useState(false)
  const intento = useRef<{ tramite: string; motivo: string; archivo: File; creditos?: number; id: string } | null>(null)
  const archivoInput = useRef<HTMLInputElement>(null)
  const motivoInput = useRef<HTMLTextAreaElement>(null)
  const confirmacionInput = useRef<HTMLInputElement>(null)
  const [archivoElegido, setArchivoElegido] = useState<File | null>(null)
  const [analisis, setAnalisis] = useState<{ archivo: File; tramite: string; recibo: string } | null>(null)
  const [revisionArchivo, setRevisionArchivo] = useState(0)
  const tipo = catalogo.find((item) => item.clave === tramite)
  const matricula = tramite === MATRICULA
  const problemaMotivo = errorMotivo(motivo)
  const mostrarMotivo = !!problemaMotivo && (motivoTocado || intentoValidar || motivo.length > 0)
  const faltaAdjunto = intentoValidar && !archivoElegido
  const faltaConfirmar = intentoValidar && !confirmado
  const vincularAnalisis = useCallback((recibo: string) => {
    if (archivoElegido) setAnalisis({ archivo: archivoElegido, tramite, recibo })
  }, [archivoElegido, tramite])

  async function registrar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    if (!tipo || ocupado) return
    setIntentoValidar(true)
    setAviso('')
    setError('')
    const archivo = archivoInput.current?.files?.[0]
    const texto = motivo.trim()
    if (problemaMotivo) {
      motivoInput.current?.focus()
      return
    }
    if (tramite === CONVALIDACION && !creditos) {
      setError('Introduce los créditos que deseas convalidar.')
      document.getElementById('creditos')?.focus()
      return
    }
    if (!archivo) {
      archivoInput.current?.focus()
      return
    }
    if (!confirmado) {
      confirmacionInput.current?.focus()
      return
    }
    if (intento.current?.tramite !== tramite || intento.current?.motivo !== texto || intento.current?.archivo !== archivo || intento.current.creditos !== creditos) {
      intento.current = { tramite, motivo: texto, archivo, creditos, id: crypto.randomUUID() }
    }

    setOcupado(true)
    setError('')
    try {
      const errorPdf = await revisarEstructuraPdf(archivo)
      if (!errorPdf) await validarAntesDeEnviar(archivo, tramite)
      if (errorPdf) {
        requestAnimationFrame(() => archivoInput.current?.focus())
        return
      }
      const recibo = analisis?.archivo === archivo && analisis.tramite === tramite ? analisis.recibo : ''
      alEnviar(await enviarSolicitud(csrf, tramite, texto, intento.current.id, archivo, recibo, creditos))
      setIntentoValidar(false)
      setMotivoTocado(false)
      setMotivo('')
      ponerUnidades('')
      setEnVivo(false)
      setConfirmado(false)
      if (archivoInput.current) archivoInput.current.value = ''
      setArchivoElegido(null)
      setAviso('Solicitud enviada. Tu código aparece en Seguimiento.')
      intento.current = null
    } catch (error) {
      setError(mensajeDeError(error))
    } finally {
      setOcupado(false)
    }
  }

  return (
    <form className="panel formulario" onSubmit={registrar} noValidate>
      <h2 className="solo-lector">Nueva solicitud</h2>
      {tipo ? (
        <>
          <div className="sugerencias-opcion">
            <label className="confirmacion">
              <input type="checkbox" checked={enVivo} disabled={ocupado}
                onChange={(evento) => setEnVivo(evento.target.checked)} aria-describedby="ayuda-en-vivo" />
              Sugerencias de IA en vivo
            </label>
            <p id="ayuda-en-vivo" className="ayuda">Comparte con Groq el motivo, el texto y los campos del PDF. Usa datos ficticios.</p>
          </div>
          <fieldset className="bloque-formulario">
            <legend><span className="con-icono"><span className="numero">01</span> Datos del trámite</span></legend>
            <div className="campo">
              <AyudaContextual titulo={<label htmlFor="tramite">Trámite</label>} asunto="selección del trámite">
                {tipo.indicaciones}
              </AyudaContextual>
              <select id="tramite" value={tramite} onChange={(evento) => alCambiar(evento.target.value)} disabled={ocupado}>
                {catalogo.map((item) => <option key={item.clave} value={item.clave}>{item.nombre}</option>)}
              </select>
              <ResumenTarifa tipo={tipo} creditos={creditos} />
              <details className="requisitos"><summary>Requisitos del trámite</summary>
                <ul>{tipo.requisitos.map((r,i) => <li key={i}>{r}</li>)}</ul>
              </details>
              {tramite === CONVALIDACION && <label>Créditos que deseas convalidar
                <input id="creditos" inputMode="numeric" maxLength={3} value={unidades} required disabled={ocupado}
                  aria-invalid={intentoValidar && !creditos} onChange={e => ponerUnidades(e.target.value)} />
              </label>}
              <RecursosTramite tramite={tipo.clave} />
            </div>
            <div className="campo">
              <label htmlFor="motivo">Motivo de la solicitud</label>
              <textarea placeholder="Indica para qué necesitas el documento" id="motivo" ref={motivoInput} value={motivo} onChange={(evento) => setMotivo(evento.target.value)}
                onBlur={() => setMotivoTocado(true)} aria-invalid={mostrarMotivo || undefined}
                aria-describedby={mostrarMotivo ? 'error-motivo' : undefined}
                rows={3} maxLength={500} disabled={ocupado} required />
              {mostrarMotivo && <p id="error-motivo" className="error error-campo">{problemaMotivo}</p>}
              <SugerenciaMotivo motivo={motivo} catalogo={catalogo} tramite={tramite} activo={enVivo && !problemaMotivo} alElegir={alCambiar} />
            </div>
          </fieldset>
          {matricula && (ficha ? <details className="requisitos">
            <summary>Revisar matrícula · {ficha.semestre} · {ficha.cursos.length} cursos</summary>
            <FichaAcademica ficha={ficha} />
          </details> : <FichaAcademica ficha={null} />)}
          <fieldset className="bloque-formulario">
            <legend><span className="con-icono"><span className="numero">02</span> Documento</span></legend>
            <div className="campo">
              <AyudaContextual titulo={<label htmlFor="adjunto">{matricula ? 'Comprobante de pago (PDF)' : 'Solicitud y comprobante (PDF)'}</label>} asunto="documento de respaldo">
                Reúne los documentos del trámite en un único PDF. En esta demostración usa un archivo ficticio.
              </AyudaContextual>
              <input id="adjunto" type="file" accept=".pdf,application/pdf" ref={archivoInput}
                onChange={() => {
                  setArchivoElegido(archivoInput.current?.files?.[0] ?? null)
                  setRevisionArchivo((actual) => actual + 1)
                }}
                aria-invalid={faltaAdjunto || undefined}
                aria-describedby={faltaAdjunto ? 'ayuda-adjunto error-adjunto' : 'ayuda-adjunto'} disabled={ocupado} required />
              {faltaAdjunto && <p id="error-adjunto" className="error error-campo">Adjunta el documento en PDF.</p>}
              <p id="ayuda-adjunto" className="ayuda">Hasta 5 MB y 15 páginas. RUTA revisará el archivo al seleccionarlo.</p>
            </div>
            <RevisionIA csrf={csrf} creditos={creditos} key={tramite + revisionArchivo + (archivoElegido ? 'pdf' : 'vacio')}
              archivo={archivoElegido} tramite={tramite} alAnalizar={vincularAnalisis} automatico={enVivo} />
          </fieldset>
          <div className="pie-formulario">
            <label className="confirmacion">
              <input type="checkbox" ref={confirmacionInput} checked={confirmado}
                onChange={(evento) => setConfirmado(evento.target.checked)} disabled={ocupado} required
                aria-invalid={faltaConfirmar || undefined} aria-describedby={faltaConfirmar ? 'error-confirmacion' : undefined} />
              Revisé la solicitud y confirmo el envío con datos ficticios.
            </label>
            {faltaConfirmar && <p id="error-confirmacion" className="error error-campo">Confirma el envío para continuar.</p>}
            {error && <p role="alert" className="error">{error}</p>}
            <button className="con-icono" disabled={ocupado || (matricula && !ficha)}><Send aria-hidden="true" /> {ocupado ? 'Enviando…' : 'Enviar solicitud'}</button>
            <p role="status" className="exito">{aviso}</p>
          </div>
        </>
      ) : <p>El catálogo todavía no tiene trámites disponibles.</p>}
    </form>
  )
}
