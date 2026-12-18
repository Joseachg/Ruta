export function errorMotivo(motivo: string) {
  if (!motivo.trim()) return 'Escribe el motivo de la solicitud.'
  if (!/\p{L}/u.test(motivo)) return 'Describe el motivo con palabras.'
  if (motivo.trim().length > 500) return 'Usa hasta 500 caracteres.'
  return ''
}
