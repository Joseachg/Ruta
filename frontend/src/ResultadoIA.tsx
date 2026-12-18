import type { Analisis } from './api'

export default function ResultadoIA({ resultado }: { resultado: Analisis }) {
  return (
    <div className="resultado-ia">
      <p>{resultado.mensaje}</p>
      {resultado.hallazgos.map((hallazgo) => (
        <div className="hallazgo" key={hallazgo.requisito}>
          <h4>{hallazgo.requisito === 'solicitud' ? 'Solicitud' : 'Comprobante de pago'}</h4>
          <span className={'estado ' + (hallazgo.estado === 'encontrado' ? 'estado-verde' : 'estado-ambar')}>
            {hallazgo.estado === 'encontrado' ? 'Texto identificado' : hallazgo.estado === 'no_corresponde' ? 'Posible documento de otro trámite' : 'Requiere revisión'}
          </span>
          {hallazgo.evidencia && <blockquote>{hallazgo.pagina && <strong>Pág. {hallazgo.pagina} · </strong>}{hallazgo.evidencia}</blockquote>}
          <p className="ayuda">{hallazgo.observacion}</p>
        </div>
      ))}
      {resultado.modelo && <small className="ayuda">Modelo {resultado.modelo}</small>}
      {resultado.fuentes.length > 0 && <details className="ayuda">
        <summary>Fuente de los requisitos</summary>
        <ul className="fuentes">
          {resultado.fuentes.map((fuente) => <li key={fuente.url}>{fuente.titulo}</li>)}
        </ul>
      </details>}
    </div>
  )
}
