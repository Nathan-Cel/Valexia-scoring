import type { TermUnit, Unit } from './api'

const nf = (options: Intl.NumberFormatOptions) => new Intl.NumberFormat('fr-FR', options)
const EUR = nf({ maximumFractionDigits: 0 })
const PCT = nf({ style: 'percent', minimumFractionDigits: 1, maximumFractionDigits: 1 })
const DEC1 = nf({ minimumFractionDigits: 1, maximumFractionDigits: 1 })
const DEC2 = nf({ minimumFractionDigits: 2, maximumFractionDigits: 2 })

export function euros(value: number | null | undefined): string {
  return value == null ? '—' : `${EUR.format(value)} €`
}

/** Montant abrégé pour les grands chiffres : 1,57 M€, 164,9 k€. */
export function eurosCompact(value: number | null | undefined): string {
  if (value == null) return '—'
  const abs = Math.abs(value)
  if (abs >= 1e9) return `${DEC2.format(value / 1e9)} Md€`
  if (abs >= 1e6) return `${DEC2.format(value / 1e6)} M€`
  if (abs >= 1e4) return `${DEC1.format(value / 1e3)} k€`
  return euros(value)
}

export function percent(value: number | null | undefined): string {
  return value == null ? '—' : PCT.format(value)
}

export function formatRatio(value: number | null | undefined, unit: Unit, compact = false): string {
  if (value == null) return '—'
  switch (unit) {
    case 'pct':
      return PCT.format(value)
    case 'x':
      return `${DEC2.format(value)} ×`
    case 'days':
      return `${EUR.format(value)} j`
    case 'months':
      return `${DEC1.format(value)} mois`
    case 'eur':
      return compact ? eurosCompact(value) : euros(value)
  }
}

/** Écart entre deux exercices : en points pour un taux, en valeur relative sinon. */
export function formatDelta(current: number, previous: number, unit: Unit): string | null {
  const sign = (n: number) => (n > 0 ? '+' : n < 0 ? '−' : '')
  if (unit === 'pct') {
    const points = (current - previous) * 100
    return `${sign(points)}${DEC1.format(Math.abs(points))} pt`
  }
  if (previous === 0) return null
  const change = (current - previous) / Math.abs(previous)
  return `${sign(change)}${PCT.format(Math.abs(change))}`
}

export function dateFr(iso: string): string {
  const [y, m, d] = iso.split('-')
  return `${d}/${m}/${y}`
}

export function siretFr(siret: string): string {
  return siret.replace(/^(\d{3})(\d{3})(\d{3})(\d{5})$/, '$1 $2 $3 $4')
}

export function familyShort(family: string): string {
  return family.replace(/^\d+\.\s*/, '')
}

/** Valeur d'une donnée du glossaire (euros, effectif, taux, liste de flux...). */
export function formatTerm(value: number | number[] | null | undefined, unit: TermUnit, compact = false): string {
  if (value == null) return '—'
  if (Array.isArray(value)) return value.map((v) => eurosCompact(v)).join(' ; ')
  if (unit === 'count') return `${EUR.format(value)}`
  if (unit === 'number') return DEC2.format(value)
  if (unit === 'eur_list') return eurosCompact(value)
  return formatRatio(value, unit, compact)
}
