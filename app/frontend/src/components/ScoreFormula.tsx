// Calcul du VALEXIA score expliqué : chaque étape montre la formule théorique, puis la même formule
// réécrite avec les chiffres réellement utilisés par le moteur (module_score) pour cet exercice.
import { useState, type ReactNode } from 'react'
import type { Exercise, Family, ScoreCap, ScoreRatio, Unit } from '../api'
import { Icon, Modal } from './ui'

const nf = (d: number) => new Intl.NumberFormat('fr-FR', { minimumFractionDigits: d, maximumFractionDigits: d })
const N1 = nf(1)
const N2 = nf(2)
const N0 = nf(0)
const PCT = new Intl.NumberFormat('fr-FR', { style: 'percent', minimumFractionDigits: 1, maximumFractionDigits: 1 })

/** Nombre écrit pour une formule : le signe moins typographique, sans symbole « × » qui se confondrait avec un produit. */
const minus = (s: string) => s.replace(/^-/, '−')
const note = (n: number) => minus(N1.format(n))
function val(v: number, unit: Unit): string {
  switch (unit) {
    case 'pct': return minus(PCT.format(v))
    case 'x': return minus(N2.format(v))
    case 'days': return `${minus(N0.format(v))} j`
    case 'months': return `${minus(N1.format(v))} mois`
    case 'eur': return `${minus(N0.format(v))} €`
  }
}
/** Valeur négative mise entre parenthèses quand elle suit un opérateur. */
const par = (s: string) => (s.startsWith('−') ? `(${s})` : s)
const OPS: Record<string, string> = { '<': '<', '<=': '≤', '>': '>', '>=': '≥' }

function Frac({ num, den }: { num: ReactNode; den: ReactNode }) {
  return (
    <span className="frac">
      <span className="frac-num">{num}</span>
      <span className="frac-den">{den}</span>
    </span>
  )
}

/** Un terme pondéré : poids × note, avec des couleurs constantes (poids = tertiaire, note = primaire). */
function Weighted({ w, n }: { w: number; n: string }) {
  return <span className="fx-term"><span className="fx-w">{w}</span><span className="fx-op">×</span><span className="fx-n">{n}</span></span>
}

function Sum({ items }: { items: ReactNode[] }) {
  return <>{items.map((it, i) => <span key={i} className="fx-sum-item">{i > 0 && <span className="fx-op">+</span>}{it}</span>)}</>
}

function Step({ n, title, children }: { n: number; title: string; children: ReactNode }) {
  return (
    <section className="fx-step">
      <header className="fx-step-head"><span className="fx-step-num">{n}</span><h3>{title}</h3></header>
      {children}
    </section>
  )
}

function Theory({ children, note: legend }: { children: ReactNode; note?: ReactNode }) {
  return (
    <div className="fx-block fx-theory">
      <span className="fx-label"><Icon name="function" size={18} />Formule</span>
      <div className="fx-math">{children}</div>
      {legend && <p className="fx-legend">{legend}</p>}
    </div>
  )
}

function Applied({ children, label = 'Avec les chiffres de l’exercice', wide = false }: { children: ReactNode; label?: string; wide?: boolean }) {
  return (
    <div className="fx-block fx-applied">
      <span className="fx-label"><Icon name="calculate" size={18} />{label}</span>
      <div className={`fx-math ${wide ? 'fx-eq' : ''}`}>{children}</div>
    </div>
  )
}

const Result = ({ children }: { children: ReactNode }) => <><span className="fx-op">=</span><strong className="fx-result">{children}</strong></>

/** Note d'un ratio, réécrite avec sa valeur et ses bornes. */
function RatioMath({ r }: { r: ScoreRatio }) {
  if (r.valeur == null || r.note == null) return null
  if (r.bornes === 'signe') {
    return <span className="fx-inline">{val(r.valeur, r.unite)} {r.valeur > 0 ? '> 0' : '≤ 0'} <Result>{note(r.note)}</Result></span>
  }
  const [x0, x100] = r.bornes
  const t = (r.valeur - x0) / (x100 - x0)
  const clamp = t < 0 ? 'borné à 0' : t > 1 ? 'borné à 100' : null
  return (
    <span className="fx-inline">
      100 <span className="fx-op">×</span>
      <Frac num={<>{val(r.valeur, r.unite)} − {par(val(x0, r.unite))}</>} den={<>{val(x100, r.unite)} − {par(val(x0, r.unite))}</>} />
      {clamp && <span className="fx-clamp">{clamp}</span>}
      <Result>{note(r.note)}</Result>
    </span>
  )
}

const STATUT: Record<string, string> = {
  manquant: 'Donnée manquante : retiré du calcul',
  'non significatif': 'Non significatif : retiré du calcul',
  'non significatif (note imposée)': 'Non significatif : note imposée',
}

function FamilyRow({ f, ratios, title, weights }: {
  f: Exercise['score']['familles'][number]; ratios: ScoreRatio[]; title: string; weights: Record<string, number>
}) {
  const [open, setOpen] = useState(false)
  const scored = ratios.filter((r) => r.note != null)
  return (
    <li className={`fx-family ${open ? 'open' : ''}`}>
      <button type="button" className="fx-family-head" aria-expanded={open} onClick={() => setOpen(!open)}>
        <Icon name="chevron_right" size={20} />
        <span className="fx-family-name">{title}</span>
        <span className="fx-family-meta">{f.ratios_notes} / {f.ratios_notables} ratios notés · poids <span className="fx-w">{f.poids}</span></span>
        <span className="fx-family-note">{f.note == null ? 'n. c.' : <span className="fx-n">{note(f.note)}</span>}</span>
      </button>
      {open && (
        <div className="fx-family-body">
          <ul className="fx-ratios">
            {ratios.map((r) => (
              <li key={r.id} className={r.note == null ? 'fx-ratio-out' : ''}>
                <div className="fx-ratio-line">
                  <span className="fx-ratio-name"><code>{r.id}</code>{r.nom}</span>
                  <span className="fx-prio" title={`Priorité ${r.priorite} : poids ${r.poids}`}>{r.priorite} · <span className="fx-w">{r.poids}</span></span>
                  <span className="fx-ratio-note">{r.note == null ? '—' : <span className="fx-n">{note(r.note)}</span>}</span>
                </div>
                <div className="fx-ratio-calc">
                  {STATUT[r.statut] && <span className="fx-status">{STATUT[r.statut]}</span>}
                  {r.statut === 'notée' && <RatioMath r={r} />}
                  {r.statut === 'notée' && r.bornes !== 'signe' && (
                    <span className="fx-bounds">0 à {val(r.bornes[0], r.unite)}, 100 à {val(r.bornes[1], r.unite)}</span>
                  )}
                </div>
              </li>
            ))}
          </ul>
          <div className="fx-math fx-eq fx-family-math">
            {f.note == null
              ? <span className="fx-status">Aucun ratio P1 noté : le thème est retiré du score.</span>
              : <>
                <span className="fx-var">N<sub>{title}</sub></span><span className="fx-op">=</span>
                <Frac num={<Sum items={scored.map((r) => <Weighted key={r.id} w={weights[r.priorite]} n={note(r.note!)} />)} />}
                  den={<Sum items={scored.map((r) => <span key={r.id} className="fx-w">{weights[r.priorite]}</span>)} />} />
                <Result>{note(f.note)}</Result>
              </>}
          </div>
        </div>
      )}
    </li>
  )
}

function CapRow({ cap }: { cap: ScoreCap }) {
  return (
    <li className={`fx-cap ${cap.actif ? 'on' : ''}`}>
      <Icon name={cap.actif ? 'block' : 'check_circle'} size={20} fill />
      <div className="fx-cap-text">
        <strong>{cap.regle}</strong>
        <span>
          {cap.conditions.map((c, i) => (
            <span key={c.ratio}>
              {i > 0 && ' et '}
              {c.nom} = {c.valeur == null ? 'n. c.' : val(c.valeur, c.unite)} (seuil {OPS[c.op]} {val(c.seuil, c.unite)})
            </span>
          ))}
        </span>
      </div>
      <span className="fx-cap-max">max {cap.plafond}</span>
    </li>
  )
}

export function ScoreFormula({ exercise, families, onClose }: { exercise: Exercise; families: Family[]; onClose: () => void }) {
  const s = exercise.score
  const d = s.detail
  const titles = Object.fromEntries(families.map((f) => [f.id, f.title]))
  const name = (id: string, fallback: string) => titles[id] ?? fallback
  const scoredFamilies = s.familles.filter((f) => f.note != null)
  const sumW = scoredFamilies.reduce((a, f) => a + f.poids, 0)
  const raw = scoredFamilies.reduce((a, f) => a + f.poids * f.note!, 0) / (sumW || 1)
  // les notes de thème sont arrondies à 0,1 : le résultat exact vient du moteur, « ≈ » signale l'arrondi
  const approx = s.score_avant_plafond != null && Math.abs(raw - s.score_avant_plafond) >= 0.05
  const activeCaps = d.plafonds.filter((c) => c.actif)
  const example = d.ratios.find((r) => r.statut === 'notée' && r.bornes !== 'signe' && r.note! > 0 && r.note! < 100)
  const coverage = s.familles.filter((f) => f.ratios_notables > 0).map((f) => {
    const rs = d.ratios.filter((r) => r.famille === f.id)
    const all = rs.reduce((a, r) => a + r.poids, 0)
    const ok = rs.filter((r) => r.note != null).reduce((a, r) => a + r.poids, 0)
    return { f, ok, all }
  })
  const level = s.score == null ? null : d.classes.find((c) => s.score! >= c.min)

  return (
    <Modal kind="sheet" className="fx-sheet" onClose={onClose}
      headline={<span className="fx-kicker">Exercice {exercise.exercice} · paramètres {s.version}</span>}
      title="Comment le VALEXIA Score est calculé">
      <div className="fx-hero">
        <span className="fx-hero-score">{s.score == null ? '—' : note(s.score)}<small>/ 100</small></span>
        {level && <span className="fx-hero-class">Niveau {level.classe} · {level.appreciation}</span>}
        <span className="fx-hero-legend"><span className="fx-w">poids</span><span className="fx-n">note</span></span>
      </div>

      <Step n={1} title="Chaque ratio reçoit une note de 0 à 100">
        <Theory note={<>x est la valeur du ratio, x₀ la valeur qui vaut 0 et x₁₀₀ celle qui vaut 100 (x₀ &gt; x₁₀₀ quand « plus bas = mieux »). Un ratio en euros est noté 100 s’il est positif, 0 sinon. Un ratio manquant n’est jamais noté 0 : il est retiré.</>}>
          <span className="fx-var">n</span><span className="fx-op">=</span>100<span className="fx-op">×</span>
          <Frac num={<>x − x₀</>} den={<>x₁₀₀ − x₀</>} />
          <span className="fx-clamp">borné entre 0 et 100</span>
        </Theory>
        {example && (
          <Applied label={`Exemple : ${example.nom}`}>
            <RatioMath r={example} />
          </Applied>
        )}
      </Step>

      <Step n={2} title="Chaque thème fait la moyenne de ses ratios">
        <Theory note={<>Moyenne pondérée par la priorité du ratio : P1 = {d.poids_priorite.P1}, P2 = {d.poids_priorite.P2}, P3 = {d.poids_priorite.P3}. Sans aucun ratio P1 noté, le thème est retiré.</>}>
          <span className="fx-var">N<sub>thème</sub></span><span className="fx-op">=</span>
          <Frac num={<>Σ <span className="fx-w">p<sub>i</sub></span> × <span className="fx-n">n<sub>i</sub></span></>} den={<>Σ <span className="fx-w">p<sub>i</sub></span></>} />
        </Theory>
        <p className="fx-hint">Ouvrez un thème pour voir le calcul de chacun de ses ratios.</p>
        <ul className="fx-families">
          {s.familles.map((f) => (
            <FamilyRow key={f.id} f={f} title={name(f.id, f.nom)} weights={d.poids_priorite}
              ratios={d.ratios.filter((r) => r.famille === f.id)} />
          ))}
        </ul>
      </Step>

      <Step n={3} title="Le score fait la moyenne des thèmes">
        <Theory note="Chaque thème a un poids sur 100. La valorisation n’entre pas dans le score de santé : elle donne la note de prix.">
          <span className="fx-var">S</span><span className="fx-op">=</span>
          <Frac num={<>Σ <span className="fx-w">W<sub>thème</sub></span> × <span className="fx-n">N<sub>thème</sub></span></>} den={<>Σ <span className="fx-w">W<sub>thème</sub></span></>} />
        </Theory>
        <Applied wide>
          {scoredFamilies.length === 0 ? <span className="fx-status">Aucun thème noté : score impossible.</span> : <>
            <span className="fx-var">S</span><span className="fx-op">=</span>
            <Frac num={<Sum items={scoredFamilies.map((f) => <Weighted key={f.id} w={f.poids} n={note(f.note!)} />)} />}
              den={<Sum items={scoredFamilies.map((f) => <span key={f.id} className="fx-w">{f.poids}</span>)} />} />
            <span className="fx-op">{approx ? '≈' : '='}</span>
            <strong className="fx-result">{note(s.score_avant_plafond ?? raw)}</strong>
          </>}
        </Applied>
        {scoredFamilies.length < s.familles.length && (
          <p className="fx-hint">Thème non noté, retiré du calcul : {s.familles.filter((f) => f.note == null).map((f) => name(f.id, f.nom)).join(', ')}.</p>
        )}
      </Step>

      <Step n={4} title="Les garde-fous plafonnent le score">
        <Theory note="Si une règle est déclenchée, le score ne peut pas dépasser son plafond ; le plus bas s’applique.">
          <span className="fx-var">S<sub>final</sub></span><span className="fx-op">=</span>min(<span className="fx-var">S</span>, plafonds déclenchés)
        </Theory>
        <ul className="fx-caps">{d.plafonds.map((c) => <CapRow key={c.regle} cap={c} />)}</ul>
        <Applied>
          <span className="fx-var">S<sub>final</sub></span><span className="fx-op">=</span>
          min({s.score_avant_plafond == null ? '—' : note(s.score_avant_plafond)}{activeCaps.map((c) => `, ${c.plafond}`).join('')})
          <Result>{s.score == null ? '—' : note(s.score)}</Result>
          {activeCaps.length === 0 && <span className="fx-clamp">aucun garde-fou déclenché</span>}
        </Applied>
      </Step>

      <Step n={5} title="Le score donne un niveau">
        <ol className="fx-scale" aria-label="Niveaux A à E">
          {[...d.classes].reverse().map((c, i, arr) => {
            const max = i === arr.length - 1 ? 100 : arr[i + 1].min
            return (
              <li key={c.classe} className={`fx-scale-${c.classe} ${level?.classe === c.classe ? 'on' : ''}`} style={{ flexGrow: max - c.min }}>
                <strong>{c.classe}</strong><span>{c.appreciation}</span><small>{c.min} – {max}</small>
              </li>
            )
          })}
        </ol>
        {s.score != null && <div className="fx-scale-marker" style={{ marginLeft: `${s.score}%` }} aria-hidden="true"><Icon name="arrow_drop_up" size={28} /></div>}
      </Step>

      <Step n={6} title="Indice de confiance">
        <Theory note={<>Part du poids des ratios réellement notés, thème par thème. Sous {Math.round(d.seuil_confiance * 100)} %, le score est affiché comme indicatif.</>}>
          <span className="fx-var">C</span><span className="fx-op">=</span>
          <Frac num={<>Σ <span className="fx-w">W<sub>thème</sub></span> × <Frac num="poids notés" den="poids notables" /></>} den={<>Σ <span className="fx-w">W<sub>thème</sub></span></>} />
        </Theory>
        <Applied wide>
          <span className="fx-var">C</span><span className="fx-op">=</span>
          <Frac
            num={<Sum items={coverage.map(({ f, ok, all }) => <span key={f.id} className="fx-term"><span className="fx-w">{f.poids}</span><span className="fx-op">×</span><Frac num={ok} den={all} /></span>)} />}
            den={<Sum items={coverage.map(({ f }) => <span key={f.id} className="fx-w">{f.poids}</span>)} />} />
          <Result>{note(s.confiance * 100)} %</Result>
        </Applied>
      </Step>

      {s.note_prix != null && (
        <p className="fx-hint"><Icon name="sell" size={18} />Note de prix {note(s.note_prix)} / 100, calculée à part avec la même méthode sur les ratios de valorisation (sous {d.seuil_prix}, le prix est jugé élevé).</p>
      )}
    </Modal>
  )
}

