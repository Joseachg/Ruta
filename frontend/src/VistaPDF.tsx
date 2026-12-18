import { useEffect, useRef, useState } from 'react'
import { ChevronLeft, ChevronRight } from 'lucide-react'
import type { PDFDocumentLoadingTask, PDFDocumentProxy, RenderTask } from 'pdfjs-dist'
import worker from 'pdfjs-dist/build/pdf.worker.min.mjs?url'

export default function VistaPDF({ url, nombre }: { url: string; nombre: string }) {
  const [pdf, setPdf] = useState<PDFDocumentProxy | null>(null)
  const [pagina, setPagina] = useState(1)
  const [zoom, setZoom] = useState(0)
  const [medidas, setMedidas] = useState({ ancho: 0, alto: 0 })
  const [recarga, setRecarga] = useState(0)
  const [error, setError] = useState('')
  const [estadoPagina, setEstadoPagina] = useState<'cargando' | 'lista' | 'error'>('cargando')
  const lienzo = useRef<HTMLCanvasElement>(null)
  const paginaVisible = useRef<HTMLDivElement>(null)

  useEffect(() => {
    paginaVisible.current?.scrollTo(0, 0)
  }, [pagina])

  useEffect(() => {
    const control = new AbortController()
    let tarea: PDFDocumentLoadingTask | undefined

    async function cargar() {
      const respuesta = await fetch(url, {
        credentials: 'same-origin', cache: 'no-store', signal: control.signal,
      })
      if (!respuesta.ok || !respuesta.headers.get('content-type')?.startsWith('application/pdf')) {
        throw new Error('PDF no disponible')
      }
      const datos = new Uint8Array(await respuesta.arrayBuffer())
      const pdfjs = await import('pdfjs-dist')
      if (control.signal.aborted) return
      pdfjs.GlobalWorkerOptions.workerSrc = worker
      tarea = pdfjs.getDocument({ data: datos, useWasm: false })
      const documento = await tarea.promise
      if (!control.signal.aborted) setPdf(documento)
    }

    cargar().catch(() => {
      if (!control.signal.aborted) setError('No pudimos mostrar este PDF. Puedes reintentar o descargarlo.')
    })
    return () => {
      control.abort()
      void tarea?.destroy().catch(() => {})
    }
  }, [url, recarga])

  useEffect(() => {
    const elemento = paginaVisible.current
    if (!elemento) return
    const observar = new ResizeObserver(() => {
      const ancho = elemento.offsetWidth
      const alto = elemento.offsetHeight
      setMedidas((actual) => actual.ancho === ancho && actual.alto === alto ? actual : { ancho, alto })
    })
    observar.observe(elemento, { box: 'border-box' })
    return () => observar.disconnect()
  }, [pdf])

  useEffect(() => {
    const canvas = lienzo.current
    if (!canvas || !pdf || !medidas.ancho) return
    let activo = true
    let render: RenderTask | undefined
    setEstadoPagina('cargando')

    async function dibujar(lamina: HTMLCanvasElement, documento: PDFDocumentProxy) {
      const hoja = await documento.getPage(pagina)
      if (!activo) return
      const original = hoja.getViewport({ scale: 1 })
      const alAncho = Math.max(1, Math.min(960, medidas.ancho - 24)) / original.width
      const aLaAltura = Math.max(1, medidas.alto - 24) / original.height
      const escala = zoom === 0 ? Math.min(alAncho, aLaAltura) : alAncho * zoom
      const vista = hoja.getViewport({ scale: escala })
      const densidad = Math.min(window.devicePixelRatio || 1, 2, Math.sqrt(8_000_000 / (vista.width * vista.height)))
      lamina.width = Math.max(1, Math.floor(vista.width * densidad))
      lamina.height = Math.max(1, Math.floor(vista.height * densidad))
      lamina.style.width = Math.floor(vista.width) + 'px'
      lamina.style.height = Math.floor(vista.height) + 'px'
      render = hoja.render({ canvas: lamina, viewport: vista, transform: [densidad, 0, 0, densidad, 0, 0] })
      await render.promise
      if (activo) setEstadoPagina('lista')
    }

    dibujar(canvas, pdf).catch(() => { if (activo) setEstadoPagina('error') })
    return () => { activo = false; render?.cancel() }
  }, [medidas, pagina, pdf, zoom])

  return (
    <section className="vista-pdf" aria-label={'Vista previa de ' + nombre}>
      <div className="marco-visor">
        {error ? <div className="mensaje-visor">
          <p role="alert" className="error">{error}</p>
          <button type="button" className="secundario" onClick={() => {
            setError('')
            setRecarga((intento) => intento + 1)
          }}>Reintentar vista previa</button>
        </div> : !pdf ? <p className="mensaje-visor" role="status">Abriendo PDF…</p> : <>
          <div className="controles-visor">
            {pdf.numPages > 1 && <div className="acciones">
              <button type="button" className="secundario con-icono" disabled={pagina <= 1}
                onClick={() => setPagina((actual) => actual - 1)}><ChevronLeft aria-hidden="true" /> Anterior</button>
              <button type="button" className="secundario con-icono" disabled={pagina >= pdf.numPages}
                onClick={() => setPagina((actual) => actual + 1)}>Siguiente <ChevronRight aria-hidden="true" /></button>
            </div>}
            <span className="ayuda" role="status">Página {pagina} de {pdf.numPages}</span>
            <label className="zoom-visor">Zoom
              <select value={zoom} onChange={(evento) => setZoom(Number(evento.target.value))}>
                <option value={0}>Página completa</option>
                <option value={1}>Ajustar al ancho</option>
                <option value={1.5}>150 %</option>
                <option value={2}>200 %</option>
              </select>
            </label>
          </div>
          <div className="hoja-visor" ref={paginaVisible} role="region" aria-label="Página del PDF" tabIndex={0} data-estado={estadoPagina}>
            {estadoPagina === 'cargando' && <p className="mensaje-visor" role="status">Cargando página…</p>}
            {estadoPagina === 'error' && <p className="mensaje-visor error" role="alert">No se pudo mostrar esta página. Puedes descargar el PDF.</p>}
            <canvas ref={lienzo} role="img" aria-label={'Página ' + pagina + ' de ' + nombre} />
          </div>
        </>}
      </div>
    </section>
  )
}
