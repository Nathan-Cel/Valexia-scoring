// Appréciation des ratios (libellé et icône), tendance d'un exercice à l'autre et ordre de lecture.
import type { Company, Exercise, RatioMeta } from './api'
import { formatDelta } from './format'

export const RATING = {
  good: { label: 'Bon', icon: 'check_circle' },
  medium: { label: 'À surveiller', icon: 'error' },
  bad: { label: 'Faible', icon: 'cancel' },
} as const

export interface Trend {
  text: string
  direction: 'up' | 'down' | 'flat'
  quality: 'good' | 'bad' | 'neutral'
  previousYear: number
}

export function trendOf(meta: RatioMeta, exercise: Exercise, company: Company): Trend | null {
  const previous = company.exercises.find((e) => e.id === exercise.n1_id)
  const now = exercise.ratios[meta.id]?.value
  const before = previous?.ratios[meta.id]?.value
  if (!previous || now == null || before == null) return null
  const text = formatDelta(now, before, meta.unit)
  if (text === null) return null
  const diff = now - before
  const direction = diff > 0 ? 'up' : diff < 0 ? 'down' : 'flat'
  const quality = meta.sense === 'neutral' || diff === 0 ? 'neutral' : (diff > 0) === (meta.sense === 'up') ? 'good' : 'bad'
  return { text, direction, quality, previousYear: previous.exercice }
}

/** Ordre de lecture : calculés d'abord (les plus faibles en premier), puis non significatifs, puis à compléter. */
export function sortRatios(items: RatioMeta[], exercise: Exercise): RatioMeta[] {
  const rank = (m: RatioMeta) => {
    const r = exercise.ratios[m.id]
    if (r.status === 'missing') return 5
    if (r.status === 'not_significant') return 4
    return { bad: 0, medium: 1, good: 2 }[r.rating ?? 'good'] + (r.rating ? 0 : 1)
  }
  return [...items].sort((a, b) => rank(a) - rank(b))
}
