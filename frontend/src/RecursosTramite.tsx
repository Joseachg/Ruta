import { Download, FileText } from 'lucide-react'

const base = import.meta.env.BASE_URL + 'tramites/constancia/'

export default function RecursosTramite({ tramite }: { tramite: string }) {
  if (tramite !== 'constancia-de-estudios-demo') return <details className="recursos-tramite">
    <summary>Documentos de práctica</summary>
    <div className="recursos-tramite-contenido">
      {tramite === 'constancia-matricula' ? <>
        <a className="documento" download href={base+'matricula-6.pdf'}>Comprobante de matrícula</a>
        <a className="documento" download href={base+'matricula-8.pdf'}>Ejemplo con importe diferente</a>
        <a className="documento" download href={base+'pago-estudios.pdf'}>Ejemplo de otro trámite</a>
      </> : <a className="documento" download href={base+'convalidacion-6.pdf'}>Solicitud y pago de seis créditos</a>}
    </div>
  </details>
  return (
    <details className="recursos-tramite">
      <summary><span className="con-icono"><FileText aria-hidden="true" /> Plantilla y documentos de ejemplo</span></summary>
      <div className="recursos-tramite-contenido">
        <p>Para el expediente, reúne la solicitud y el comprobante en un PDF.</p>
        <ul>
          <li><a className="documento con-icono" href={base + 'solicitud-constancia-ruta.pdf'} download>
            <Download aria-hidden="true" /> Plantilla rellenable de solicitud
          </a></li>
          <li><a className="documento con-icono" href={base + 'expediente-constancia-ejemplo.pdf'} download>
            <Download aria-hidden="true" /> Ejemplo completo: solicitud y comprobante
          </a></li>
          <li><a className="documento con-icono" href={base + 'documento-fuera-de-tramite.pdf'} download>
            <Download aria-hidden="true" /> Ejemplo de archivo equivocado
          </a></li>
        </ul>
      </div>
    </details>
  )
}
