import { useEffect, useState } from 'react'
import { CircleAlert, ReceiptText } from 'lucide-react'
import { compararPago, CONVALIDACION, mensajeDeError } from './api'
import type { Comparacion, Tramite } from './api'

const soles = (valor: number) => 'S/ ' + valor.toFixed(2).replace('.', ',')
const etiquetas: Record<string,string> = { monto:'Importe', codigo:'Código', operacion:'Referencia', fecha:'Fecha', concepto:'Concepto' }

export function ResumenTarifa({ tipo, creditos }: { tipo: Tramite; creditos?: number }) {
  const unidad = tipo.clave === CONVALIDACION
  return <div className="tarifa">
    <strong>{soles(Number(tipo.tarifa))}{unidad && ' por crédito'}</strong>
    <span>{tipo.plazo} {tipo.plazo === 1 ? 'día hábil' : 'días hábiles'}</span>
    <span>{tipo.codigo_pago ? 'Código ' + tipo.codigo_pago : 'Código por confirmar'}</span>
    {unidad && !!creditos && <strong>Total estimado {soles(Number(tipo.tarifa) * creditos)}</strong>}
  </div>
}

export function LecturaPago({ pago }: { pago: Comparacion }) {
  const campos = Object.entries(pago.campos)
  return <section className={'lectura ' + (pago.avisos.length ? 'alerta-pago' : '')}>
    <h4 className="con-icono">{pago.avisos.length ? <CircleAlert aria-hidden="true"/> : <ReceiptText aria-hidden="true"/>}
      {pago.avisos.length ? 'Revisa el comprobante' : 'Datos compatibles con la tarifa'}</h4>
    {pago.avisos.map(aviso => <p key={aviso}>{aviso}</p>)}
    {campos.length > 0 && <details open={pago.avisos.length > 0}>
      <summary>Datos leídos del PDF</summary>
      {campos.map(([campo,dato]) => <div className="dato-pago" key={campo}>
        <span>{etiquetas[campo]}</span><strong>{dato.valor}</strong><small>Pág. {dato.pagina}</small>
      </div>)}
    </details>}
    <small>Referencia {soles(Number(pago.esperado))}{pago.codigo && ' · ' + pago.codigo}. Solo Caja puede confirmar el pago.</small>
  </section>
}

export function PreviaPago({ archivo, tramite, csrf, creditos }: {
  archivo: File; tramite: string; csrf: string; creditos?: number
}) {
  const [pago, resultado] = useState<Comparacion>()
  const [error, avisar] = useState('')
  useEffect(() => {
    const control = new AbortController()
    resultado(undefined)
    avisar('')
    if (tramite === CONVALIDACION && !creditos) return
    const espera = window.setTimeout(() => {
      compararPago(csrf, tramite, archivo, control.signal, creditos)
        .then(dato => { if (!control.signal.aborted) resultado(dato) })
        .catch(e => { if (!control.signal.aborted) avisar(mensajeDeError(e)) })
    }, 300)
    return () => { clearTimeout(espera); control.abort() }
  }, [archivo, tramite, csrf, creditos])
  if (tramite === CONVALIDACION && !creditos) return <p>Indica los créditos para comparar el importe.</p>
  return <div aria-live="polite">{pago ? <LecturaPago pago={pago} /> :
    <p className={error ? 'error' : 'ayuda'}>{error || 'Comparando los datos del comprobante…'}</p>}</div>
}
