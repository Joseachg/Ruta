import { useEffect, useState } from 'react'
import { FileCheck2, FileWarning, QrCode } from 'lucide-react'
import { verificarRegistro, mensajeDeError } from './api'
import type { Adjunto } from './api'
import DocumentoAdjunto from './DocumentoAdjunto'

export function Entrega({ documento }: { documento: Adjunto }) {
  return (
    <section className="entrega">
      <h3 className="con-icono"><FileCheck2 aria-hidden="true" /> Documento disponible</h3>
      <DocumentoAdjunto adjunto={documento} />
      <a className="documento con-icono" href={'/?verificar=' + documento.id} target="_blank" rel="noreferrer">
        <QrCode aria-hidden="true" /> Verificar el archivo original
      </a>
    </section>
  )
}

export function Verificacion({ token }: { token: string }) {
  const [registro, setRegistro] = useState<{ fecha: string; sha256: string } | null>(null)
  const [error, setError] = useState('')
  const [coincide, setCoincide] = useState<boolean | null>(null)
  const [leyendo, setLeyendo] = useState(false)
  useEffect(() => {
    let activo = true
    verificarRegistro(token).then(dato => { if (activo) setRegistro(dato) })
      .catch(e => { if (activo) setError(mensajeDeError(e)) })
    return () => { activo = false }
  }, [token])

  async function comprobar(archivo?: File) {
    setCoincide(null)
    setError('')
    if (!archivo || !registro) return
    if (archivo.size > 5 * 1024 * 1024) return setError('El PDF original de RUTA debe pesar menos de 5 MB.')
    setLeyendo(true)
    try {
      const hash = await crypto.subtle.digest('SHA-256', await archivo.arrayBuffer())
      const huella = Array.from(new Uint8Array(hash), byte => byte.toString(16).padStart(2, '0')).join('')
      setCoincide(huella === registro.sha256)
    } catch {
      setError('No se pudo comparar el archivo. Usa un navegador actualizado en HTTPS o localhost.')
    } finally {
      setLeyendo(false)
    }
  }

  return (
    <main className="contenedor verificacion">
      <a className="documento" href="/">Volver a RUTA</a>
      <h1>Verificar constancia</h1>
      <p>Documento de prueba sin validez oficial.</p>
      {registro ? <>
        <h2>Registro del {registro.fecha.split('-').reverse().join('/')}</h2>
        <p>Selecciona el PDF para comprobar si coincide con el original. El archivo permanece en tu dispositivo.</p>
        <label htmlFor="verificar">Constancia en PDF</label>
        <input id="verificar" type="file" accept=".pdf" disabled={leyendo}
          onChange={evento => comprobar(evento.target.files?.[0])} />
        <div role="status">
          {leyendo && 'Comparando…'}
          {coincide === true && <strong className="exito con-icono"><FileCheck2 aria-hidden="true" /> El archivo coincide con el original.</strong>}
          {coincide === false && <strong className="error con-icono"><FileWarning aria-hidden="true" /> El archivo difiere del original.</strong>}
        </div>
      </> : !error && <p role="status">Consultando registro…</p>}
      {error && <p role="alert" className="error">{error}</p>}
    </main>
  )
}
