import type { Exercise, Segment } from '../api'
import type { ReactNode } from 'react'
import { euros, eurosCompact, percent } from '../format'
import { Term } from './Glossary'

const SERIES = [
  { key: 'CA', label: 'Chiffre d’affaires' },
  { key: 'EBE', label: 'EBE' },
  { key: 'RN', label: 'Résultat net' },
] as const

function Legend({ items }: { items: { label: ReactNode; slot: number; detail?: string; id: string }[] }) {
  return (
    <ul className="legend">
      {items.map((it) => (
        <li key={it.id}><span className={`swatch s${it.slot}`} />{it.label}{it.detail && <em>{it.detail}</em>}</li>
      ))}
    </ul>
  )
}

/** Chiffre d'affaires, EBE et résultat net par exercice : barres groupées sur un seul axe en euros. */
export function EvolutionChart({ exercises }: { exercises: Exercise[] }) {
  const values = exercises.flatMap((e) => SERIES.map((s) => e.kpis[s.key] ?? 0))
  const max = Math.max(0, ...values)
  const min = Math.min(0, ...values)
  const span = max - min || 1
  const zero = (max / span) * 100 // position de la ligne zéro depuis le haut, en %
  const direct = exercises.length * SERIES.length <= 9

  return (
    <figure className="chart">
      <Legend items={SERIES.map((s, i) => ({ id: s.key, label: <Term k={s.key}>{s.label}</Term>, slot: i + 1 }))} />
      <div className="bars" style={{ ['--zero' as string]: `${zero}%` }}>
        {exercises.map((e) => (
          <div className="bars-group" key={e.id}>
            <div className="bars-plot">
              {SERIES.map((s, i) => {
                const v = e.kpis[s.key]
                if (v == null) return <div className="bar-slot" key={s.key} />
                const height = (Math.abs(v) / span) * 100
                return (
                  <div className="bar-slot" key={s.key} tabIndex={0} data-tip={`${s.label} ${e.exercice} : ${euros(v)}`}>
                    <div className={`bar s${i + 1} ${v < 0 ? 'neg' : ''}`}
                      style={v >= 0 ? { bottom: `${100 - zero}%`, height: `${height}%` } : { top: `${zero}%`, height: `${height}%` }}>
                      {direct && <span className="bar-label">{eurosCompact(v)}</span>}
                    </div>
                  </div>
                )
              })}
            </div>
            <div className="bars-x">{e.exercice}</div>
          </div>
        ))}
      </div>
    </figure>
  )
}

function StackedBar({ title, segments, total }: { title: string; segments: Segment[]; total: number }) {
  const positive = segments.filter((s) => s.value > 0)
  const sum = positive.reduce((acc, s) => acc + s.value, 0) || 1
  return (
    <div className="stack">
      <div className="stack-head"><span>{title}</span><strong>{euros(total)}</strong></div>
      <div className="stack-bar">
        {positive.map((s) => (
          <div key={s.label} className={`stack-seg s${segments.indexOf(s) + 1}`} style={{ flexGrow: s.value / sum }}
            tabIndex={0} data-tip={`${s.label} : ${euros(s.value)} (${percent(s.value / sum)})`} />
        ))}
      </div>
      <Legend items={segments.map((s, i) => ({
        id: s.label, label: s.label, slot: i + 1,
        detail: s.value > 0 ? percent(s.value / sum) : `${euros(s.value)} (négatif, hors barre)`,
      }))} />
    </div>
  )
}

export function StructureChart({ exercise }: { exercise: Exercise }) {
  const s = exercise.structure
  return (
    <figure className="chart">
      <StackedBar title="Actif" segments={s.actif} total={s.total_actif} />
      <StackedBar title="Passif" segments={s.passif} total={s.total_passif} />
    </figure>
  )
}

/** Du chiffre d'affaires au résultat net : une barre par solde, à la même échelle. */
export function SigChart({ exercise }: { exercise: Exercise }) {
  const max = Math.max(1, ...exercise.sig.map((r) => Math.abs(r.value ?? 0)))
  const ca = exercise.sig[0]?.value
  return (
    <figure className="chart">
      <table className="sig">
        <tbody>
          {exercise.sig.map((row) => (
            <tr key={row.key}>
              <th scope="row"><Term k={row.key}>{row.label}</Term></th>
              <td className="sig-track" tabIndex={0}
                data-tip={row.value == null ? `${row.label} : non disponible` : `${euros(row.value)}${ca ? ` · ${percent(row.value / ca)} du CA` : ''}`}>
                {row.value != null && (
                  <div className={`sig-bar ${row.value < 0 ? 'neg' : ''}`} style={{ width: `${(Math.abs(row.value) / max) * 100}%` }} />
                )}
              </td>
              <td className="num">{eurosCompact(row.value)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </figure>
  )
}

/** Mini-courbe de tendance d'un ratio sur les exercices disponibles (au moins trois points). */
export function Sparkline({ values }: { values: number[] }) {
  const min = Math.min(...values)
  const max = Math.max(...values)
  const span = max - min || 1
  const points = values.map((v, i) => [4 + (i / (values.length - 1)) * 72, 4 + (1 - (v - min) / span) * 20] as const)
  const [lx, ly] = points[points.length - 1]
  return (
    <svg className="spark" viewBox="0 0 80 28" width="80" height="28" aria-hidden="true">
      <polyline points={points.map((p) => p.join(',')).join(' ')} fill="none" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx={lx} cy={ly} r="3" />
    </svg>
  )
}
