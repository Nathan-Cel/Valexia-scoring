// Executive Summary : la lecture en une page du dernier exercice (tendance, confiance, chiffres clés sur 3 ans,
// forces, risques et prochaines vérifications). Les règles sont calculées par le serveur et restent provisoires.
import type { Company, ConfidenceDimension, ConfidenceDetail, ExecutiveSummary, KpiKey, NoteP1, TrendLevel } from '../api'
import { eurosCompact, euros, formatDelta, formatRatio } from '../format'
import { Term } from './Glossary'
import { Icon } from './ui'

const LEVEL: Record<TrendLevel, { label: string; icon: string; tone: 'good' | 'medium' | 'bad' | 'neutral' }> = {
  amelioration_forte: { label: 'Amélioration significative', icon: 'trending_up', tone: 'good' },
  amelioration: { label: 'Amélioration modérée', icon: 'trending_up', tone: 'good' },
  stable: { label: 'Stabilité', icon: 'trending_flat', tone: 'neutral' },
  degradation: { label: 'Dégradation modérée', icon: 'trending_down', tone: 'medium' },
  degradation_forte: { label: 'Dégradation significative', icon: 'trending_down', tone: 'bad' },
}

// chiffres clés, dans l'ordre de lecture d'un compte de résultat puis d'un bilan ; `up` : plus élevé = mieux
const ROWS: { key: KpiKey | 'EBE_RETRAITE'; label: string; term?: string; up: boolean }[] = [
  { key: 'CA', label: 'Chiffre d’affaires', up: true },
  { key: 'EBE', label: 'EBE comptable', up: true },
  { key: 'EBE_RETRAITE', label: 'EBE retraité', up: true },
  { key: 'RN', label: 'Résultat net', up: true },
  { key: 'CAF', label: 'CAF', up: true },
  { key: 'FCF', label: 'Free cash flow', up: true },
  { key: 'TRESO_NETTE', label: 'Trésorerie nette', term: 'R10.3', up: true },
  { key: 'DETTE_NETTE', label: 'Dette nette', up: false },
  { key: 'CP', label: 'Capitaux propres', up: true },
]

// niveau d'alerte du Risk Engine -> libellé, icône et ton
const ALERTE = {
  critical: { label: 'Critical', icon: 'block', tone: 'bad' },
  major: { label: 'Major', icon: 'error', tone: 'bad' },
  warning: { label: 'Warning', icon: 'warning', tone: 'medium' },
} as const

const DIMENSIONS: Record<ConfidenceDimension, { label: string; help: string }> = {
  completude: { label: 'Complétude', help: 'Part des ratios réellement calculés' },
  fiabilite: { label: 'Fiabilité de l’extraction', help: 'Part des données lues dans le PDF (ni absentes, ni saisies à la main)' },
  coherence: { label: 'Cohérence comptable', help: 'Part des contrôles comptables réussis' },
  actualite: { label: 'Actualité', help: 'Nombre d’exercices (3 attendus), durée de 12 mois, ancienneté des comptes' },
}

/** Confidence Score : note globale, niveau, les 4 dimensions et les contrôles comptables. */
function ConfidenceCard({ detail, conf, nb }: { detail: ConfidenceDetail; conf: number; nb: number }) {
  const echecs = detail.controles.filter((c) => c.statut === 'echec')
  const verifiables = detail.controles.filter((c) => c.statut !== 'non_verifiable').length
  const reussis = verifiables - echecs.length
  const nonVerif = detail.controles.length - verifiables
  const tone = detail.bloquants.length || detail.niveau === 'insuffisante' ? 'exec-bad'
    : detail.niveau === 'indicative' ? 'exec-medium' : ''
  return (
    <div className={`exec-card exec-conf ${tone}`}>
      <span className="exec-kicker">Confidence Score</span>
      <strong className="exec-big">{conf} %</strong>
      <span className="exec-sub">{detail.libelle} · {nb} exercice{nb > 1 ? 's' : ''}{nb < 3 && ' sur 3 attendus'}</span>
      <ul className="conf-dims">
        {(Object.keys(DIMENSIONS) as ConfidenceDimension[]).map((k) => (
          <li key={k} title={DIMENSIONS[k].help}>
            <span className="conf-dim-label">{DIMENSIONS[k].label}<small>{detail.poids[k]} %</small></span>
            <span className="exec-meter" aria-hidden="true"><span style={{ width: `${detail.dimensions[k] * 100}%` }} /></span>
            <span className="conf-dim-value">{Math.round(detail.dimensions[k] * 100)}</span>
          </li>
        ))}
      </ul>
      <ul className="conf-controls" aria-label="Contrôles comptables">
        <li className={`conf-${echecs.length ? 'echec' : 'ok'}`}>
          <Icon name={echecs.length ? 'cancel' : 'check_circle'} size={16} fill />
          Contrôles comptables : {reussis} réussi{reussis > 1 ? 's' : ''} sur {verifiables}
          {nonVerif > 0 && <span className="muted"> · {nonVerif} non vérifiable{nonVerif > 1 ? 's' : ''}</span>}
        </li>
        {echecs.map((c) => (
          <li key={c.id} className="conf-echec" title={c.detail}>
            <Icon name="cancel" size={16} fill />{c.libelle} : {c.detail}
          </li>
        ))}
      </ul>
      {detail.bloquants.map((b) => <p key={b} className="exec-rupture"><Icon name="block" size={18} fill />{b}</p>)}
    </div>
  )
}

const pts = (n: number) => `${n > 0 ? '+' : n < 0 ? '−' : ''}${Math.abs(n).toFixed(1).replace('.', ',')} pts`

function RatioLine({ n, company }: { n: NoteP1; company: Company }) {
  const meta = company.catalog.find((m) => m.id === n.id)
  return (
    <>
      <Term k={n.id}>{n.nom}</Term>
      <span className="exec-val">{meta && n.valeur != null ? formatRatio(n.valeur, meta.unit, true) : '—'} · note {Math.round(n.note)}/100</span>
    </>
  )
}

export function Executive({ company, resume }: { company: Company; resume: ExecutiveSummary }) {
  const cols = company.exercises.slice(-3)
  const t = resume.tendance
  const level = t?.niveau ? LEVEL[t.niveau] : null
  const conf = Math.round(resume.confiance * 100)

  return (
    <section className="exec" aria-label="Executive Summary">
      <div className="section-head">
        <h2>Executive Summary <span className="exec-year">exercice {resume.exercice}</span></h2>
        <span className="assist-chip" title={`Tendance : moyenne de l’évolution du score et du solde des indicateurs (voir documentation/tendance-et-risques.md). Force : note ≥ ${resume.seuils.force}. Risque : note ≤ ${resume.seuils.risque}.`}>
          <Icon name="science" size={18} />Règles provisoires
        </span>
      </div>

      <div className="exec-top">
        <div className={`exec-card exec-trend exec-${level?.tone ?? 'neutral'}`}>
          <span className="exec-kicker">Tendance</span>
          {t && level ? (
            <>
              <strong className="exec-big"><Icon name={level.icon} size={28} />{level.label}</strong>
              <span className="exec-sub">{t.delta != null && <>{pts(t.delta)} sur le score · </>}{t.signaux.filter((s) => s.qualite === 'good').length} indicateur(s) en amélioration, {t.signaux.filter((s) => s.qualite === 'bad').length} en dégradation depuis {t.depuis}</span>
              {t.signaux.length > 0 && (
                <ul className="exec-signals" aria-label="Indicateurs qui ont bougé">
                  {t.signaux.map((s) => (
                    <li key={s.key} className={`trend trend-${s.qualite}`} title={`${euros(s.avant)} → ${euros(s.apres)}`}>
                      <Icon name={s.sens === 'hausse' ? 'arrow_upward' : 'arrow_downward'} size={16} />{s.label}
                    </li>
                  ))}
                </ul>
              )}
              {t.ruptures.length > 0 && (
                <p className="exec-rupture"><Icon name="warning" size={18} fill />Ruptures depuis {t.depuis} : {t.ruptures.join(' ; ')}</p>
              )}
            </>
          ) : (
            <>
              <strong className="exec-big">Non disponible</strong>
              <span className="exec-sub">Il faut le bilan de l’exercice précédent pour mesurer une tendance.</span>
            </>
          )}
        </div>

        <ConfidenceCard detail={company.exercises[company.exercises.length - 1].score.confiance_detail} conf={conf}
          nb={resume.nb_exercices} />
      </div>

      <div className="table-wrap card">
        <table className="data exec-kpis">
          <thead>
            <tr>
              <th>Chiffres clés</th>
              {cols.map((e) => <th key={e.id} className="num">{e.exercice}</th>)}
              {cols.length > 1 && <th className="num">Variation</th>}
            </tr>
          </thead>
          <tbody>
            {ROWS.map((r) => {
              const key = r.key
              const values = cols.map((e) => key === 'EBE_RETRAITE' ? e.ebe.ebe_retraite : e.kpis[key])
              const [before, now] = values.slice(-2)
              const delta = cols.length > 1 && now != null && before != null ? formatDelta(now, before, 'eur') : null
              const good = now != null && before != null && now !== before && (now > before) === r.up
              return (
                <tr key={r.key}>
                  <th scope="row">{r.key === 'EBE_RETRAITE'
                    ? <>{r.label}{cols.every((e) => e.ebe.lignes.length === 0) && <span className="exec-val"> = comptable (aucun retraitement validé)</span>}</>
                    : <Term k={r.term ?? r.key}>{r.label}</Term>}</th>
                  {values.map((v, i) => <td key={cols[i].id} className="num" title={v == null ? undefined : euros(v)}>{eurosCompact(v)}</td>)}
                  {cols.length > 1 && (
                    <td className="num">{delta
                      ? <span className={`trend trend-${now === before ? 'neutral' : good ? 'good' : 'bad'}`}>
                        <Icon name={now! > before! ? 'arrow_upward' : now! < before! ? 'arrow_downward' : 'arrow_forward'} size={16} />{delta}</span>
                      : '—'}</td>
                  )}
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>

      <div className="exec-lists">
        <div className="exec-card">
          <h3><Icon name="thumb_up" size={20} />Forces</h3>
          {resume.forces.length === 0 ? <p className="muted">Aucun ratio prioritaire noté {resume.seuils.force} ou plus.</p> : (
            <ul className="exec-list">
              {resume.forces.map((n) => <li key={n.id}><Icon name="check_circle" size={18} fill /><span><RatioLine n={n} company={company} /></span></li>)}
            </ul>
          )}
        </div>
        <div className="exec-card">
          <h3><Icon name="report" size={20} />Risques</h3>
          {resume.risques.length === 0 ? <p className="muted">Aucune alerte ni ratio prioritaire noté {resume.seuils.risque} ou moins.</p> : (
            <ul className="exec-list exec-risks">
              {resume.risques.map((r) => r.type === 'alerte'
                ? <li key={r.code} title={r.explication}><Icon name={ALERTE[r.niveau].icon} size={18} fill />
                  <span><strong>{r.titre}</strong>
                    <span className={`rating rating-compact rating-${ALERTE[r.niveau].tone}`}>{ALERTE[r.niveau].label}</span>
                    <span className="exec-val">{r.explication}</span></span></li>
                : <li key={r.id}><Icon name="cancel" size={18} fill /><span><RatioLine n={r} company={company} /></span></li>)}
            </ul>
          )}
        </div>
        <div className="exec-card exec-next">
          <h3><Icon name="checklist" size={20} />Prochaines vérifications</h3>
          <ul className="exec-list">
            {resume.verifications.map((v) => <li key={v.texte}><Icon name="arrow_right_alt" size={18} /><span>{v.texte}</span></li>)}
          </ul>
        </div>
      </div>
    </section>
  )
}
