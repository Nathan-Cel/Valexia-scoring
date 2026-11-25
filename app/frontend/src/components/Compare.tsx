// Comparatif : les ratios en lignes, les exercices en colonnes, avec la note de chaque thème et le score de chaque année.
import { useMemo, useState } from 'react'
import { api, type Company, type Exercise, type Family, type RatioMeta } from '../api'
import { formatDelta, formatRatio } from '../format'
import { Sparkline } from './Charts'
import { ButtonGroup, FilterChip, Icon, RATING } from './ui'

type Filter = 'p1' | 'degrade' | 'manquant'

interface Variation { text: string; quality: 'good' | 'bad' | 'neutral'; direction: 'up' | 'down' | 'flat' }

/** Variation entre les deux derniers exercices affichés où le ratio est calculé. */
function variation(meta: RatioMeta, cols: Exercise[]): Variation | null {
  const [before, now] = cols.slice(-2).map((e) => e.ratios[meta.id]?.value ?? null)
  if (cols.length < 2 || now == null || before == null) return null
  const text = formatDelta(now, before, meta.unit)
  if (text === null) return null
  const diff = now - before
  return {
    text,
    direction: diff > 0 ? 'up' : diff < 0 ? 'down' : 'flat',
    quality: meta.sense === 'neutral' || diff === 0 ? 'neutral' : (diff > 0) === (meta.sense === 'up') ? 'good' : 'bad',
  }
}

const ARROW = { up: 'arrow_upward', down: 'arrow_downward', flat: 'arrow_forward' }
const note = (n: number | null | undefined) => (n == null ? '—' : String(Math.round(n)))

function Cell({ meta, exercise, onOpen }: { meta: RatioMeta; exercise: Exercise; onOpen: () => void }) {
  const r = exercise.ratios[meta.id]
  const label = r.status === 'ok' ? formatRatio(r.value, meta.unit, true) : r.status === 'missing' ? 'manquant' : 'n. s.'
  return (
    <td className="num">
      <button type="button" className={`cmp-cell ${r.status !== 'ok' ? 'cmp-cell-off' : ''}`} onClick={onOpen}
        title={`${meta.name} · ${exercise.exercice} : ${r.status === 'ok' ? (r.rating ? RATING[r.rating].label : 'sans seuil') : r.message ?? ''}`}>
        {r.status === 'ok' && r.rating && <span className={`cmp-dot cmp-${r.rating}`}><Icon name={RATING[r.rating].icon} size={14} fill /></span>}
        {label}
      </button>
    </td>
  )
}

export function Compare({ company, families, onOpen }: {
  company: Company; families: Family[]; onOpen: (ratioId: string, exerciseId: number) => void
}) {
  const [range, setRange] = useState<'3' | 'all'>('3')
  const [filters, setFilters] = useState<Set<Filter>>(new Set())
  const [query, setQuery] = useState('')
  const cols = range === '3' ? company.exercises.slice(-3) : company.exercises
  const last = cols[cols.length - 1]
  const toggle = (f: Filter) => setFilters((s) => { const n = new Set(s); if (n.has(f)) n.delete(f); else n.add(f); return n })

  const groups = useMemo(() => {
    const q = query.trim().toLowerCase()
    const keep = (m: RatioMeta) => {
      if (q && !m.name.toLowerCase().includes(q) && !m.id.toLowerCase().includes(q)) return false
      if (filters.has('p1') && m.priority !== 'P1') return false
      if (filters.has('degrade') && variation(m, cols)?.quality !== 'bad') return false
      if (filters.has('manquant') && last.ratios[m.id].status === 'ok') return false
      return true
    }
    return families.map((f) => ({ family: f, items: company.catalog.filter((m) => m.famille === f.id && keep(m)) }))
      .filter((g) => g.items.length)
  }, [company.catalog, families, filters, query, cols, last])

  const span = cols.length + 3
  return (
    <div className="ratios-tab">
      <div className="filters">
        <label className="search-bar">
          <Icon name="search" />
          <input type="search" placeholder="Rechercher un ratio" value={query} onChange={(e) => setQuery(e.target.value)} />
        </label>
        {company.exercises.length > 3 && (
          <ButtonGroup label="Exercices affichés" value={range} onChange={setRange}
            options={[{ value: '3', label: '3 derniers' }, { value: 'all', label: `Tous (${company.exercises.length})` }]} />
        )}
        <a className="btn btn-outlined" href={api.csvUrl(company.id)} download><Icon name="download" size={20} />CSV tous exercices</a>
      </div>
      <div className="chips" role="group" aria-label="Filtres">
        <FilterChip selected={filters.has('p1')} onClick={() => toggle('p1')}>Priorité P1</FilterChip>
        <FilterChip selected={filters.has('degrade')} onClick={() => toggle('degrade')}>En dégradation</FilterChip>
        <FilterChip selected={filters.has('manquant')} onClick={() => toggle('manquant')}>Non calculés en {last.exercice}</FilterChip>
      </div>

      {cols.length < 2 && (
        <p className="muted">Un seul exercice : ajoutez le bilan d’une autre année pour comparer.</p>
      )}

      <div className="table-wrap card">
        <table className="data cmp">
          <thead>
            <tr>
              <th>Ratio</th>
              {cols.map((e) => <th key={e.id} className="num">{e.exercice}</th>)}
              <th className="num">Variation</th>
              <th className="cmp-spark-col"><span className="sr-only">Évolution</span></th>
            </tr>
          </thead>
          <tbody>
            <tr className="cmp-score">
              <th scope="row">VALEXIA Score <span className="muted">(provisoire)</span></th>
              {cols.map((e) => (
                <td key={e.id} className="num"><strong>{note(e.score.score)}</strong>{e.score.classe && <span className="cmp-class">{e.score.classe}</span>}</td>
              ))}
              <td className="num">{(() => {
                const [a, b] = cols.slice(-2).map((e) => e.score.score)
                if (cols.length < 2 || a == null || b == null) return '—'
                const d = b - a
                return <span className={`trend trend-${d > 0 ? 'good' : d < 0 ? 'bad' : 'neutral'}`}>
                  <Icon name={ARROW[d > 0 ? 'up' : d < 0 ? 'down' : 'flat']} size={16} />{d > 0 ? '+' : ''}{Math.round(d)} pts</span>
              })()}</td>
              <td />
            </tr>
            {groups.length === 0 && <tr><td colSpan={span} className="muted">Aucun ratio ne correspond à ces filtres.</td></tr>}
            {groups.map((g) => (
              <FamilyRows key={g.family.id} family={g.family} items={g.items} cols={cols} onOpen={onOpen} />
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

function FamilyRows({ family, items, cols, onOpen }: {
  family: Family; items: RatioMeta[]; cols: Exercise[]; onOpen: (ratioId: string, exerciseId: number) => void
}) {
  return (
    <>
      <tr className="cmp-family">
        <th scope="rowgroup">{family.title}</th>
        {cols.map((e) => {
          const f = e.score.familles.find((x) => x.id === family.id)
          return <td key={e.id} className="num">{f ? <span title="Note du thème sur 100">{note(f.note)}<small>/100</small></span> : ''}</td>
        })}
        <td /><td />
      </tr>
      {items.map((m) => {
        const v = variation(m, cols)
        const history = cols.map((e) => e.ratios[m.id]?.value).filter((x): x is number => x != null)
        return (
          <tr key={m.id}>
            <th scope="row" className="cmp-name">
              <span>{m.name}</span>
              <span className="cmp-meta"><code>{m.id}</code>{m.priority}</span>
            </th>
            {cols.map((e) => <Cell key={e.id} meta={m} exercise={e} onOpen={() => onOpen(m.id, e.id)} />)}
            <td className="num">
              {v ? <span className={`trend trend-${v.quality}`}><Icon name={ARROW[v.direction]} size={16} />{v.text}</span> : '—'}
            </td>
            <td className="cmp-spark-col">{history.length >= 3 && <Sparkline values={history} />}</td>
          </tr>
        )
      })}
    </>
  )
}
