import worker from 'pdfjs-dist/build/pdf.worker.min.mjs?url'
import { errorMotivo } from './validarFormulario'

const MESES = [
  'enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto',
  'septiembre', 'octubre', 'noviembre', 'diciembre',
]

function fechaValida(texto: string) {
  const valor = texto.toLowerCase().replace('setiembre', 'septiembre').trim()
  const diaPrimero = valor.match(/(?:^|[\s,])(\d{1,2})[\/.-](\d{1,2})[\/.-](\d{4})$/)
  const literal = valor.match(/(?:^|[\s,])(\d{1,2}) de ([a-z]+) de (\d{4})$/)
  const anioPrimero = valor.match(/(?:^|[\s,])(\d{4})-(\d{1,2})-(\d{1,2})$/)
  const partes = diaPrimero ? [Number(diaPrimero[3]), Number(diaPrimero[2]), Number(diaPrimero[1])]
    : literal ? [Number(literal[3]), MESES.indexOf(literal[2]) + 1, Number(literal[1])]
    : anioPrimero ? anioPrimero.slice(1).map(Number) : null
  if (!partes) return false
  const [anio, mes, dia] = partes
  const fecha = new Date(Date.UTC(anio, mes - 1, dia))
  return fecha.getUTCFullYear() === anio && fecha.getUTCMonth() === mes - 1 && fecha.getUTCDate() === dia
}

const campos = {
  nombres: ['Nombres y apellidos', (valor: string) => /\p{L}/u.test(valor) ? '' : 'Escribe los nombres y apellidos.'],
  codigo: ['Código de estudiante', (valor: string) => /^[\p{L}\d][\p{L}\d._-]{2,29}$/u.test(valor) ? '' : 'Usa de 3 a 30 caracteres y evita los espacios.'],
  programa: ['Programa y ciclo académico', (valor: string) => /\p{L}/u.test(valor) ? '' : 'Indica el programa y el ciclo.'],
  correo: ['Correo de contacto', (valor: string) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(valor) ? '' : 'Usa un correo válido, como nombre@example.org.'],
  fecha: ['Lugar y fecha', (valor: string) => fechaValida(valor) ? '' : 'Usa una fecha válida, como 04/12/2026.'],
  motivo: ['Motivo de la solicitud', errorMotivo],
} as const

const cache = new WeakMap<File, Promise<{ etiqueta: string; error: string }[] | null>>()

export function revisarCamposPlantillaPdf(archivo: File) {
  const resultado = cache.get(archivo) ?? inspeccionar(archivo)
  cache.set(archivo, resultado)
  return resultado
}

export async function validarAntesDeEnviar(archivo: File, tramite: string) {
  if (tramite !== 'constancia-de-estudios-demo') return
  const errores = await revisarCamposPlantillaPdf(archivo)
  if (errores?.length) throw new Error('Corrige el PDF antes de enviarlo. Revisa los avisos del documento.')
}

async function inspeccionar(archivo: File) {
  const datos = new Uint8Array(await archivo.arrayBuffer())
  const pdfjs = await import('pdfjs-dist')
  pdfjs.GlobalWorkerOptions.workerSrc = worker
  const carga = pdfjs.getDocument({ data: datos, useWasm: false })

  try {
    const documento = await carga.promise
    if (documento.numPages > 15) return [{ etiqueta: 'Extensión', error: 'Reduce el PDF a 15 páginas.' }]
    const portada = await (await documento.getPage(1)).getTextContent()
    const lineas = portada.items.flatMap(item => 'str' in item ? [item.str] : [])
    if (lineas.some(texto => /^solicitud de (convalidaci[oó]n|matr[ií]cula|retiro)\b/i.test(texto))) {
      return [{ etiqueta: 'Trámite incorrecto', error: 'Adjunta la solicitud de constancia de estudios.' }]
    }
    if (!lineas.some(texto => texto.includes('PLANTILLA RELLENABLE RUTA'))) return null
    const valores = await documento.getFieldObjects()
    if (!valores?.size) return null

    return Object.entries(campos).flatMap(([clave, [etiqueta, validar]]) => {
      const campo = valores.get(clave)?.find((item) => 'value' in item)
      const valor = campo && 'value' in campo && typeof campo.value === 'string' ? campo.value.trim() : ''
      const error = valor ? validar(valor) : 'Completa este campo.'
      return error ? [{ etiqueta, error }] : []
    })
  } catch {
    return [{ etiqueta: 'Lectura', error: 'Usa un PDF legible y sin contraseña.' }]
  } finally {
    await carga.destroy()
  }
}
