import { useCallback, useEffect, useRef, useState } from 'react'
import { ScanText } from 'lucide-react'
import { analizarPDF, mensajeDeError, revisarEstructuraPdf } from './api'
import type { Analisis } from './api'
import { PreviaPago } from './Pago'
import ResultadoIA from './ResultadoIA'
import AyudaContextual from './AyudaContextual'
import { revisarCamposPlantillaPdf } from './camposPlantillaPdf'

export default function RevisionIA({ csrf, creditos, archivo, tramite, alAnalizar, automatico = false }: {
  csrf: string; creditos?: number
  archivo: File | null; tramite: string; alAnalizar?: (recibo: string) => void; automatico?: boolean
}) {
  const [resultado, setResultado] = useState<Analisis | null>(null)
  const [ocupado, setOcupado] = useState(false)
  const [error, setError] = useState('')
  const [validacion, setValidacion] = useState<{ archivo: File; error: string } | null>(null)
  const manual = useRef<AbortController | null>(null)
  const [campos, setCampos] = useState<Awaited<ReturnType<typeof revisarCamposPlantillaPdf>>>()

  useEffect(() => {
    if (!archivo) return
    let activo = true
    revisarEstructuraPdf(archivo).then((mensaje) => {
      if (activo) setValidacion({ archivo, error: mensaje })
    }).catch(() => {
      if (activo) setValidacion({ archivo, error: 'No se pudo leer el archivo.' })
    })
    return () => { activo = false; manual.current?.abort() }
  }, [archivo])

  const legible = archivo !== null && validacion?.archivo === archivo && !validacion.error

  useEffect(() => {
    if (!legible || !archivo || tramite !== 'constancia-de-estudios-demo') return
    let activa = true
    revisarCamposPlantillaPdf(archivo).then((avisos) => {
      if (activa) setCampos(avisos)
    }).catch(() => {
      if (activa) setCampos([{ etiqueta: 'Lectura', error: 'No se pudo abrir el PDF.' }])
    })
    return () => { activa = false }
  }, [archivo, tramite, legible])
  const valido = legible && (tramite !== 'constancia-de-estudios-demo' || (campos !== undefined && !campos?.length))
  const revisar = useCallback(async (control: AbortController) => {
    if (!archivo || !valido) return
    setOcupado(true)
    setError('')
    try {
      const respuesta = await analizarPDF(archivo, tramite, control.signal)
      if (!control.signal.aborted) {
        setResultado(respuesta)
        alAnalizar?.(respuesta.recibo ?? '')
      }
    } catch (error) {
      if (!control.signal.aborted) setError(mensajeDeError(error) + ' Puedes continuar con revisión humana.')
    } finally {
      if (!control.signal.aborted) setOcupado(false)
    }
  }, [archivo, valido, tramite, alAnalizar])

  useEffect(() => {
    if (!automatico || !valido || resultado) return
    manual.current?.abort()
    const control = new AbortController()
    void revisar(control)
    return () => { control.abort(); setOcupado(false) }
  }, [automatico, valido, resultado, revisar])

  return (
    <>
    {archivo && valido && <PreviaPago csrf={csrf} archivo={archivo} tramite={tramite} creditos={creditos} />}
    <section className="respuesta" aria-label="Revisión con inteligencia artificial">
      <AyudaContextual asunto="revisión con IA" titulo={
        <h3 className="con-icono"><ScanText aria-hidden="true" /> Revisión con IA</h3>
      }>
        La IA revisa si el concepto del comprobante coincide y busca la solicitud cuando corresponde. Corrige los errores del formulario antes del envío. Las sugerencias de IA son orientativas.
      </AyudaContextual>
      <p className="ayuda">Envía el texto y los campos del PDF a Groq. Usa datos ficticios.</p>
      {archivo && validacion?.archivo !== archivo && <p role="status" className="ayuda">Comprobando el archivo…</p>}
      {validacion?.error && <p role="alert" className="error">{validacion.error}</p>}
      <div aria-live="polite" className="avisos-campos-pdf">
        {campos && (campos.length > 0 ? <div className="observacion">
          <h4>Corrige el documento antes de enviarlo</h4>
          <ul>{campos.map(({ etiqueta, error }) => <li key={etiqueta}><strong>{etiqueta}.</strong> {error}</li>)}</ul>
        </div> : <p className="exito">Los campos editables de la plantilla están completos.</p>)}
      </div>
      {ocupado && <p role="status" className="ayuda">Analizando PDF…</p>}
      {(!automatico || error) && <button type="button" className="secundario" disabled={!valido || ocupado} onClick={() => {
        const control = new AbortController()
        manual.current = control
        void revisar(control)
      }}>{error ? 'Reintentar análisis del PDF' : 'Revisar PDF con IA'}</button>}
      {error && <p role="alert" className="error">{error}</p>}
      <div aria-live="polite">{resultado && <ResultadoIA resultado={resultado} />}</div>
    </section>
    </>
  )
}
