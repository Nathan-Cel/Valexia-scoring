// Ratios : ligne de liste segmentée (niveau 2) et feuille de détail avec décomposition du calcul (niveau 3).
import type { KeyboardEvent } from 'react'
import type { Company, Exercise, RatioMeta } from '../api'
import { dateFr, familyShort, formatRatio } from '../format'
import { RATING, trendOf, type Trend } from '../ratings'
import { Sparkline } from './Charts'
import { FormulaTree, ReadableFormula, Term } from './Glossary'
import { useGlossary } from './glossaryContext'
import { MissingHelp } from './Missing'
import { Button, Icon, Modal, RatingChip } from './ui'

const SENSE_TEXT = { up: 'Plus élevé = mieux', down: 'Plus bas = mieux', neutral: 'À interpréter selon le contexte' }

const ARROW = { up: 'arrow_upward', down: 'arrow_downward', flat: 'arrow_forward' }

export function TrendText({ trend, long = false }: { trend: Trend; long?: boolean }) {
  const word = { good: 'amélioration', bad: 'dégradation', neutral: 'variation' }[trend.quality]
  return (
    <span className={`trend trend-${trend.quality}`} title={`${word} par rapport à ${trend.previousYear}`}>
      <Icon name={ARROW[trend.direction]} size={16} />
      {trend.text}
      {long ? <span className="trend-vs"> vs {trend.previousYear}</span> : <span className="sr-only"> ({word} par rapport à {trend.previousYear})</span>}
    </span>
  )
}

const activate = (fn: () => void) => (e: KeyboardEvent) => {
  if (e.target === e.currentTarget && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); fn() }
}

/** Une ligne de liste : appréciation, nom, valeur, tendance. Clic : détail du ratio. */
export function RatioRow({ meta, exercise, company, onOpen, onFill }: {
  meta: RatioMeta; exercise: Exercise; company: Company; onOpen: () => void; onFill: () => void
}) {
  const r = exercise.ratios[meta.id]
  const trend = trendOf(meta, exercise, company)
  const history = company.exercises.map((e) => e.ratios[meta.id]?.value).filter((v): v is number => v != null)
  const lead = r.status !== 'ok' ? 'remove' : r.rating ? RATING[r.rating].icon : 'analytics'
  return (
    <li className={`list-item ratio-row status-${r.status} ${r.rating ? `lead-${r.rating}` : ''}`} role="button" tabIndex={0}
      aria-label={`${meta.name} : détail`} onClick={onOpen} onKeyDown={activate(onOpen)}>
      <span className="list-lead"><Icon name={lead} fill={r.status === 'ok' && !!r.rating} /></span>
      <span className="list-text">
        <span className="list-headline">{meta.name}</span>
        <span className="list-supporting">
          {r.status === 'ok' && (
            <>
              {r.rating ? RATING[r.rating].label : 'Sans seuil'}
              {trend && <> · <TrendText trend={trend} /></>}
            </>
          )}
          {r.status === 'missing' && <>Il manque : {r.missing_label}</>}
          {r.status === 'not_significant' && <>{r.message?.replace('non significatif : ', 'Non significatif : ')}</>}
        </span>
      </span>
      {r.status === 'ok' && history.length >= 3 && <Sparkline values={history} />}
      {r.status === 'ok' && <span className="list-value">{formatRatio(r.value, meta.unit, true)}</span>}
      {r.status === 'missing' && r.saisissable && (
        <Button variant="tonal" icon="edit" onClick={(e) => { e.stopPropagation(); onFill() }}>Saisir</Button>
      )}
      <Icon name="chevron_right" />
    </li>
  )
}

export function RatioList({ items, exercise, company, onOpen, onFill }: {
  items: RatioMeta[]; exercise: Exercise; company: Company; onOpen: (id: string) => void; onFill: (key: string | null, ratioId?: string) => void
}) {
  return (
    <ul className="list">
      {items.map((m) => <RatioRow key={m.id} meta={m} exercise={exercise} company={company} onOpen={() => onOpen(m.id)}
        onFill={() => onFill(exercise.ratios[m.id].missing_key, m.id)} />)}
    </ul>
  )
}

function thresholdText(meta: RatioMeta): string | null {
  if (!meta.seuils || meta.sense === 'neutral') return null
  const [good, bad] = meta.seuils
  const f = (v: number) => formatRatio(v, meta.unit)
  if (good === bad) return meta.sense === 'up' ? `Bon si ≥ ${f(good)}, faible en dessous` : `Bon si ≤ ${f(good)}, faible au-dessus`
  return meta.sense === 'up'
    ? `Bon si ≥ ${f(good)} · à surveiller entre ${f(bad)} et ${f(good)} · faible sous ${f(bad)}`
    : `Bon si ≤ ${f(good)} · à surveiller entre ${f(good)} et ${f(bad)} · faible au-dessus de ${f(bad)}`
}

export function RatioSheet({ meta, exercise, company, onClose, onFill, onChanged, notify }: {
  meta: RatioMeta; exercise: Exercise; company: Company; onClose: () => void; onFill: () => void
  onChanged: (company: Company) => void; notify: (message: string, level?: 'error') => void
}) {
  const { glossary } = useGlossary()
  const r = exercise.ratios[meta.id]
  const trend = trendOf(meta, exercise, company)
  const thresholds = thresholdText(meta)
  return (
    <Modal kind="sheet" title={meta.name} onClose={onClose}
      headline={<span className="sheet-kicker">{familyShort(meta.family)} · clôture {dateFr(exercise.date_cloture)}</span>}>
      <div className={`hero-value hero-${r.status}`}>
        {r.status === 'ok' && (
          <>
            <strong>{formatRatio(r.value, meta.unit)}</strong>
            <span className="hero-meta">
              {r.rating && <RatingChip rating={r.rating} />}
              {trend && <TrendText trend={trend} long />}
            </span>
          </>
        )}
        {r.status === 'missing' && (
          <span className="hero-missing"><Icon name="block" />Non calculé : il manque « {r.missing_label} ».</span>
        )}
        {r.status === 'not_significant' && (
          <span className="hero-missing"><Icon name="block" />{r.message?.replace('non significatif : ', 'Non significatif : ')}.</span>
        )}
      </div>

      {r.status === 'missing' && r.missing_key && (
        <MissingHelp key={`${exercise.id}-${r.missing_key}`} exercise={exercise} ratio={r} onGoParams={onFill} onChanged={onChanged} notify={notify} />
      )}

      {glossary?.terms[meta.id]?.definition && <p className="sheet-definition">{glossary.terms[meta.id].definition}</p>}

      <section className="sheet-section">
        <h3>Comment il est calculé</h3>
        <p className="sheet-formula"><Term k={meta.id}>{meta.name}</Term> = <ReadableFormula formula={meta.formula} /></p>
        <FormulaTree formula={meta.formula} />
        <p className="sheet-hint"><Icon name="touch_app" size={18} />Touchez un terme pour sa définition, la flèche pour détailler son calcul.</p>
      </section>

      <section className="sheet-section">
        <h3>Comment le lire</h3>
        <dl className="facts">
          <dt>Sens</dt><dd>{SENSE_TEXT[meta.sense]}</dd>
          {thresholds && <><dt>Seuils</dt><dd>{thresholds} <span className="muted">(proposition, à valider)</span></dd></>}
          {meta.benchmark && <><dt>Repère</dt><dd>{meta.benchmark}</dd></>}
          <dt>Source</dt><dd>{meta.source}</dd>
          <dt>Référence</dt><dd>{meta.id} · priorité {meta.priority}{meta.requested && ' · demandé dans la fiche VALEXIA'}</dd>
          <dt>Version</dt><dd>formule {r.version} · paramètres du score {exercise.score.version}</dd>
        </dl>
      </section>

      {company.exercises.length > 1 && (
        <section className="sheet-section">
          <h3>Historique</h3>
          <ul className="list list-compact">
            {company.exercises.map((e) => {
              const v = e.ratios[meta.id]
              return (
                <li key={e.id} className={`list-item ${e.id === exercise.id ? 'current' : ''}`}>
                  <span className="list-text">
                    <span className="list-headline">{e.exercice}</span>
                    <span className="list-supporting">
                      {v.status === 'ok' ? (v.rating ? RATING[v.rating].label : 'Calculé') : v.status === 'missing' ? `Il manque : ${v.missing_label}` : 'Non significatif'}
                    </span>
                  </span>
                  <span className="list-value">{formatRatio(v.value, meta.unit)}</span>
                </li>
              )
            })}
          </ul>
        </section>
      )}
    </Modal>
  )
}
