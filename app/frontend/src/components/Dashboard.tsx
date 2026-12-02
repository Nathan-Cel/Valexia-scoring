// Tableau de bord d'une entreprise, en trois niveaux :
//   1. Synthèse : chiffres clés et une tuile par famille de ratios
//   2. Famille : les ratios de la famille en liste, avec son graphique
//   3. Détail d'un ratio (feuille latérale) : calcul décomposé jusqu'à la liasse
import { useCallback, useEffect, useMemo, useRef, useState, type FormEvent, type ReactNode, type Ref } from 'react'
import { api, ApiError, type FinKey, type Company, type Exercise, type Family, type Glossary, type ParamKey, type PdfTarget, type Rating, type RatioMeta, type ScoreClass, type ValexiaScore } from '../api'
import { dateFr, euros, formatRatio, formatTerm, siretFr } from '../format'
import { EvolutionChart, SigChart, StructureChart } from './Charts'
import { Compare } from './Compare'
import { Executive } from './Executive'
import { GlossaryProvider, Term, TermInfo, useGlossary } from './Glossary'
import { OverridesCard } from './Missing'
import { FindInPdfButton, PdfFind } from './PdfFind'
import { Retraitements } from './Retraitements'
import { Valorisation } from './Valorisation'
import { RatioList, RatioSheet, sortRatios, trendOf, TrendText } from './Ratios'
import { DropZone } from './Upload'
import { Banner, Button, ButtonGroup, FilterChip, Icon, IconButton, RATING, RatingChip, Tabs } from './ui'

type Tab = 'synthese' | 'comparatif' | 'ratios' | 'ebe' | 'liasse' | 'hypotheses'

interface Props {
  company: Company
  glossary: Glossary | null
  busy: boolean
  onFiles: (files: File[]) => void
  onChanged: (company: Company) => void
  onDeleteCompany: () => void
  onDeleteExercise: (exercise: Exercise) => void
  notify: (message: string, level?: 'error') => void
}


const PARAM_KEYS = { PRIX: 1, WACC: 1, FCF_PREV: 1 }

const FAMILY_ICON: Record<string, string> = {
  R01: 'trending_up', R02: 'pie_chart', R03: 'savings', R04: 'balance', R05: 'shield',
  R06: 'water_drop', R07: 'autorenew', R08: 'payments', R09: 'sell', R10: 'account_balance_wallet',
}

export function Dashboard({ company, glossary, busy, onFiles, onChanged, onDeleteCompany, onDeleteExercise, notify }: Props) {
  const [exerciseId, setExerciseId] = useState<number | null>(null)
  const [tab, setTab] = useState<Tab>('synthese')
  const [family, setFamily] = useState<string | null>(null)
  const [openRatio, setOpenRatio] = useState<string | null>(null)
  const [focusParam, setFocusParam] = useState<ParamKey | null>(null)
  const [renaming, setRenaming] = useState(false)
  const [pdfTarget, setPdfTarget] = useState<PdfTarget | null>(null)
  const top = useRef<HTMLDivElement>(null)

  const exercise = company.exercises.find((e) => e.id === exerciseId) ?? company.exercises[company.exercises.length - 1]
  const meta = company.catalog.find((m) => m.id === openRatio)
  const families = glossary?.families ?? []
  const familyData = families.find((f) => f.id === family)

  const goTab = (t: Tab) => { setTab(t); setFamily(null) }
  const openFamily = (id: string) => { setFamily(id); top.current?.scrollIntoView({ block: 'start' }) }
  const fill = useCallback((key: string | null, ratioId?: string) => {
    // une donnée de la liasse se saisit dans le détail du ratio, à côté de son emplacement probable dans le PDF
    if (key && ratioId && !(key in PARAM_KEYS)) { setOpenRatio(ratioId); return }
    setOpenRatio(null)
    setFocusParam((key as ParamKey) ?? 'PRIX')
    setTab('hypotheses')
    setFamily(null)
  }, [])

  const rename = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    const name = String(new FormData(e.currentTarget).get('name') ?? '').trim()
    setRenaming(false)
    if (!name || name === company.name) return
    try {
      onChanged(await api.patchCompany(company.id, { name }))
    } catch (err) {
      notify(err instanceof ApiError ? err.message : 'Renommage impossible.', 'error')
    }
  }

  const [writing, setWriting] = useState(false)
  const downloadReport = async () => {
    setWriting(true)
    try {
      const { markdown, filename } = await api.rapport(company.id)
      const link = document.createElement('a')
      link.href = URL.createObjectURL(new Blob([markdown], { type: 'text/markdown;charset=utf-8' }))
      link.download = filename
      link.click()
      URL.revokeObjectURL(link.href)
    } catch (err) {
      notify(err instanceof ApiError ? err.message : 'Rapport impossible à générer.', 'error')
    } finally {
      setWriting(false)
    }
  }

  return (
    <GlossaryProvider glossary={glossary} exercise={exercise ?? null} catalog={company.catalog}
      onOpenRatio={setOpenRatio} onEditParam={fill} onShowInPdf={setPdfTarget}>
      <DropZone onFiles={onFiles} disabled={busy} className="dashboard">
        {(over, browse) => (
          <>
            {over && <div className="drop-overlay"><Icon name="upload_file" />Déposez pour ajouter des exercices à {company.name}</div>}
            <div ref={top} />

            <header className="dash-head">
              <div className="dash-title">
                {renaming ? (
                  <form onSubmit={rename} className="rename">
                    <label className="text-field">
                      <span className="text-field-label">Nom de l’entreprise</span>
                      <input name="name" defaultValue={company.name} maxLength={120} autoFocus
                        onKeyDown={(e) => e.key === 'Escape' && setRenaming(false)} />
                    </label>
                    <Button variant="filled" type="submit">Renommer</Button>
                    <Button onClick={() => setRenaming(false)}>Annuler</Button>
                  </form>
                ) : (
                  <h1 className="display">
                    {company.name}
                    <IconButton icon="edit" label="Renommer l’entreprise" onClick={() => setRenaming(true)} />
                  </h1>
                )}
                <p className="dash-meta">
                  SIRET {siretFr(company.siret)}
                  {exercise && <> · exercice clos le {dateFr(exercise.date_cloture)}{exercise.duree_mois ? ` · ${exercise.duree_mois} mois` : ''}</>}
                </p>
              </div>
              <div className="dash-actions">
                <Button variant="tonal" icon="add" onClick={browse} disabled={busy}>Ajouter un bilan</Button>
                {exercise && <a className="btn btn-outlined" href={api.csvUrl(company.id, exercise.id)} download><Icon name="download" size={20} />CSV</a>}
                {exercise && <Button variant="outlined" icon={writing ? 'hourglass_top' : 'auto_awesome'} onClick={downloadReport} disabled={writing}>
                  {writing ? 'Rédaction…' : 'Rapport IA'}</Button>}
                <IconButton icon="delete" label="Supprimer l’entreprise" onClick={onDeleteCompany} />
              </div>
            </header>

            {!exercise ? (
              <div className="empty">
                <span className="empty-shape" aria-hidden="true"><Icon name="description" size={36} /></span>
                <h2>Aucun exercice</h2>
                <p>Cette entreprise n’a plus de bilan. Ajoutez un PDF pour retrouver son tableau de bord.</p>
                <Button variant="filled" icon="upload" onClick={browse} disabled={busy}>Ajouter un bilan</Button>
              </div>
            ) : (
              <>
                <div className="dash-bar">
                  {company.exercises.length > 1 && tab !== 'comparatif' && (
                    <ButtonGroup label="Exercice" value={exercise.id} onChange={setExerciseId}
                      options={company.exercises.map((e) => ({ value: e.id, label: String(e.exercice) }))} />
                  )}
                  <Tabs value={tab} onChange={goTab} tabs={[
                    { value: 'synthese', label: 'Synthèse' },
                    { value: 'comparatif', label: 'Comparatif' },
                    { value: 'ratios', label: 'Tous les ratios' },
                    { value: 'ebe', label: 'EBE retraité' },
                    { value: 'liasse', label: 'Liasse' },
                    { value: 'hypotheses', label: 'Hypothèses' },
                  ]} />
                </div>

                {exercise.notes.map((n) => <Banner key={n.code + n.message} level={n.level}>{n.message}</Banner>)}

                {tab === 'synthese' && !familyData && (
                  <Synthese company={company} exercise={exercise} families={families} onFamily={openFamily} onFill={fill} />
                )}
                {tab === 'synthese' && familyData && (
                  <FamilyView family={familyData} company={company} exercise={exercise} onBack={() => setFamily(null)}
                    onOpen={setOpenRatio} onFill={fill} />
                )}
                {tab === 'comparatif' && (
                  <Compare company={company} families={families}
                    onOpen={(ratioId, exerciseId) => { setExerciseId(exerciseId); setOpenRatio(ratioId) }} />
                )}
                {tab === 'ratios' && <AllRatios company={company} exercise={exercise} families={families} onOpen={setOpenRatio} onFill={fill} />}
                {tab === 'ebe' && <Retraitements company={company} exercise={exercise} onChanged={onChanged} notify={notify} />}
                {tab === 'liasse' && <LiasseTab exercise={exercise} onDelete={() => onDeleteExercise(exercise)} onFind={setPdfTarget} />}
                {tab === 'hypotheses' && (
                  <>
                    <ParamsTab company={company} focus={focusParam} onChanged={onChanged} notify={notify} />
                    {company.valorisation && <Valorisation v={company.valorisation} />}
                    <OverridesCard exercise={exercise} onChanged={onChanged} notify={notify} />
                  </>
                )}

                {meta && <RatioSheet meta={meta} exercise={exercise} company={company} onClose={() => setOpenRatio(null)}
                  onFill={() => fill(exercise.ratios[meta.id].missing_key)} onChanged={onChanged} notify={notify} />}
                {pdfTarget && <PdfFind target={pdfTarget} onClose={() => setPdfTarget(null)} />}
              </>
            )}
          </>
        )}
      </DropZone>
    </GlossaryProvider>
  )
}

// ---------------------------------------------------------------- niveau 1 : synthèse
function Synthese({ company, exercise, families, onFamily, onFill }: {
  company: Company; exercise: Exercise; families: Family[]; onFamily: (id: string) => void; onFill: (key: string | null, ratioId?: string) => void
}) {
  const fillable = company.catalog.filter((m) => exercise.ratios[m.id].saisie === 'parametre').length
  const healthFamilies = new Set(exercise.score.familles.map((f) => f.id))

  return (
    <div className="synthese">
      <ScoreCard company={company} viewed={exercise} families={families} onFamily={onFamily} />

      {company.resume && <Executive company={company} resume={company.resume} />}

      <div className="section-head">
        <h2>Diagnostic par thème</h2>
        {fillable > 0 && <Button icon="tune" onClick={() => onFill(null)}>Compléter {fillable} ratio{fillable > 1 ? 's' : ''}</Button>}
      </div>
      <div className="family-grid">
        {/* seuls les thèmes du score de santé : la valorisation (prix) se lit à part, dans Tous les ratios et le Comparatif */}
        {families.filter((f) => healthFamilies.has(f.id)).map((f) => <FamilyTile key={f.id} family={f} company={company} exercise={exercise} onOpen={() => onFamily(f.id)} onFill={onFill} />)}
      </div>
    </div>
  )
}

// Niveau A-E -> ton de l'appréciation (mêmes couleurs que les ratios : jamais la couleur seule)
const CLASS_TONE: Record<ScoreClass, Rating> = { A: 'good', B: 'good', C: 'medium', D: 'bad', E: 'bad' }
const noteText = (n: number) => n.toFixed(1).replace('.', ',').replace(',0', '')

// Le VALEXIA score est unique : celui du dernier exercice, qui décide de la reprise aujourd'hui.
// Les exercices précédents ne servent qu'à montrer son évolution.
function ScoreCard({ company, viewed, families, onFamily }: {
  company: Company; viewed: Exercise; families: Family[]; onFamily: (id: string) => void
}) {
  const latest = company.exercises[company.exercises.length - 1]
  const score: ValexiaScore = latest.score
  const global = company.resume?.score_global
  const tone = score.classe ? CLASS_TONE[score.classe] : null
  const titles = Object.fromEntries(families.map((f) => [f.id, f.title]))
  const history = company.exercises.filter((e) => e.score.score != null)
  const before = history.length > 1 && history[history.length - 1].id === latest.id ? history[history.length - 2] : null
  const delta = before && score.score != null ? score.score - before.score.score! : null
  // thème qui a le plus bougé dans le sens du score, pour expliquer la variation
  const driver = before && delta != null && Math.abs(delta) >= 1
    ? score.familles
      .map((f) => ({ f, d: f.note != null ? f.note - (before.score.familles.find((g) => g.id === f.id)?.note ?? f.note) : 0 }))
      .sort((a, b) => (delta < 0 ? a.d - b.d : b.d - a.d))[0]
    : null

  return (
    <section className={`score-card ${tone ? `score-${tone}` : ''}`} aria-label="VALEXIA Score">
      <div className="score-main">
        <div className="score-shape" aria-hidden="true">
          <span className="score-number">{score.score == null ? '—' : Math.round(score.score)}</span>
          <span className="score-max">/ 100</span>
        </div>
        <div className="score-text">
          <h2>VALEXIA Score <span className="score-year">exercice {latest.exercice}</span></h2>
          {score.classe && tone ? (
            <span className={`rating rating-${tone} score-class`}>
              <Icon name={RATING[tone].icon} size={18} fill />Niveau {score.classe} · {score.appreciation}
            </span>
          ) : <p>Score impossible : trop peu de ratios calculés.</p>}
          <p className="score-reco"><Icon name="gavel" size={18} />{score.recommandation}</p>
          <p className="score-meta">
            Confidence Score {Math.round(score.confiance * 100)} %
            {score.note_prix != null && <> · note de prix {Math.round(score.note_prix)} / 100</>}
          </p>
          {global && (
            <p className="score-meta" title={`Poids : ${global.exercices.map((ex, i) => `${ex} ${Math.round(global.poids[i] * 100)} %`).join(', ')}. Avec 60/30/10 : ${noteText(global.moyenne_variante)}.`}>
              Score global sur {global.exercices.length} exercice{global.exercices.length > 1 ? 's' : ''}
              {global.exercices.length < 3 && ' (3 attendus)'} : <strong>{noteText(global.score)}</strong> · niveau {global.classe}
              {global.regle && <> · ramené au dernier exercice ({global.regle} ; moyenne {noteText(global.moyenne)})</>}
            </p>
          )}
          {history.length > 1 && (
            <div className="score-history" aria-label="Évolution du score">
              {history.map((e, i) => (
                <span key={e.id} className="score-step">
                  {i > 0 && <Icon name="arrow_forward" size={16} />}
                  <span className={e.id === viewed.id && viewed.id !== latest.id ? 'score-step-viewed' : ''}>
                    {e.exercice} : <strong>{Math.round(e.score.score!)}</strong>
                  </span>
                </span>
              ))}
              {delta != null && (
                <span className={`trend trend-${delta > 0 ? 'good' : delta < 0 ? 'bad' : 'neutral'}`}>
                  <Icon name={delta > 0 ? 'arrow_upward' : delta < 0 ? 'arrow_downward' : 'arrow_forward'} size={16} />
                  {delta > 0 ? '+' : ''}{noteText(delta)} pts
                </span>
              )}
            </div>
          )}
          {driver && Math.abs(driver.d) >= 1 && (
            <p className="score-meta">
              {delta! < 0 ? 'Baisse' : 'Hausse'} portée surtout par {titles[driver.f.id] ?? driver.f.nom} ({driver.d > 0 ? '+' : ''}{Math.round(driver.d)} pts).
            </p>
          )}
          {viewed.id !== latest.id && (
            <p className="score-meta">Vous consultez l’exercice {viewed.exercice} : le score affiché reste celui du dernier exercice ({latest.exercice}).</p>
          )}
          {score.plafonds.length > 0 && (
            <p className="score-cap"><Icon name="warning" size={18} fill />
              Score plafonné{score.score_avant_plafond != null && <> (sans garde-fou : {noteText(score.score_avant_plafond)})</>} : {score.plafonds.join(' ; ')}.
            </p>
          )}
        </div>
      </div>

      <ul className="score-families" aria-label="Note par thème">
        {score.familles.map((f) => (
          <li key={f.id}>
            <button type="button" className="score-family" onClick={() => onFamily(f.id)}
              title={`${f.ratios_notes} ratio${f.ratios_notes > 1 ? 's' : ''} noté${f.ratios_notes > 1 ? 's' : ''} sur ${f.ratios_notables} · poids ${f.poids} / 100`}>
              <span className="score-family-name">{titles[f.id] ?? f.nom}<span className="score-family-weight">poids {f.poids}</span></span>
              <span className="score-bar" aria-hidden="true"><span style={{ width: `${f.note ?? 0}%` }} /></span>
              <span className="score-family-note">{f.note == null ? 'n. c.' : Math.round(f.note)}</span>
            </button>
          </li>
        ))}
      </ul>
    </section>
  )
}

function FamilyTile({ family, company, exercise, onOpen, onFill }: {
  family: Family; company: Company; exercise: Exercise; onOpen: () => void; onFill: (key: string | null, ratioId?: string) => void
}) {
  const meta = company.catalog.find((m) => m.id === family.headline)!
  const r = exercise.ratios[meta.id]
  const trend = trendOf(meta, exercise, company)
  const members = company.catalog.filter((m) => m.famille === family.id)
  const tally = { good: 0, medium: 0, bad: 0 }
  members.forEach((m) => { const rating = exercise.ratios[m.id].rating; if (rating) tally[rating] += 1 })
  const tone = r.status === 'ok' && r.rating ? r.rating : 'none'

  return (
    <article className={`family tone-${tone}`} onClick={onOpen}>
      <div className="family-top">
        <span className="family-icon" aria-hidden="true"><Icon name={FAMILY_ICON[family.id] ?? 'analytics'} fill /></span>
        <button type="button" className="family-title" onClick={(e) => { e.stopPropagation(); onOpen() }}>
          {family.title}
          <Icon name="arrow_forward" size={20} />
        </button>
      </div>
      <p className="family-question">{family.question}</p>

      <div className="family-headline">
        <Term k={meta.id}>{meta.name}</Term>
        {r.status === 'ok' ? (
          <>
            <span className="family-value">{formatRatio(r.value, meta.unit, true)}</span>
            <span className="family-meta">
              {r.rating && <RatingChip rating={r.rating} compact />}
              {trend && <TrendText trend={trend} long />}
            </span>
          </>
        ) : (
          <span className="family-missing">
            {r.status === 'missing' ? `Il manque : ${r.missing_label}` : 'Non significatif'}
            {r.saisissable && <Button variant="tonal" icon="edit" onClick={(e) => { e.stopPropagation(); onFill(r.missing_key, meta.id) }}>Saisir</Button>}
          </span>
        )}
      </div>

      <p className="family-tally">
        {(['good', 'medium', 'bad'] as const).filter((k) => tally[k] > 0).map((k) => (
          <span key={k} className={`tally tally-${k}`}><Icon name={RATING[k].icon} size={16} fill />{tally[k]} {RATING[k].label.toLowerCase()}</span>
        ))}
        <span className="tally-total">{members.length} ratios</span>
      </p>
    </article>
  )
}

// ---------------------------------------------------------------- niveau 2 : une famille
const FAMILY_CHART: Record<string, { title: string; render: (c: Company, e: Exercise) => ReactNode }> = {
  R01: { title: 'Activité et résultats par exercice', render: (c) => <EvolutionChart exercises={c.exercises} /> },
  R02: { title: 'Du chiffre d’affaires au résultat net', render: (_, e) => <SigChart exercise={e} /> },
  R05: { title: 'Structure du bilan', render: (_, e) => <StructureChart exercise={e} /> },
}

function FamilyView({ family, company, exercise, onBack, onOpen, onFill }: {
  family: Family; company: Company; exercise: Exercise; onBack: () => void; onOpen: (id: string) => void; onFill: (key: string | null, ratioId?: string) => void
}) {
  const [all, setAll] = useState(false)
  const members = useMemo(() => sortRatios(company.catalog.filter((m) => m.famille === family.id), exercise), [company.catalog, family.id, exercise])
  const essential = members.filter((m) => m.priority === 'P1' || m.id === family.headline)
  const shown = all || essential.length === 0 ? members : essential
  const hidden = members.length - shown.length
  const chart = FAMILY_CHART[family.id]

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape' && !document.querySelector('.scrim, .rich-tooltip')) onBack() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onBack])

  return (
    <div className="family-view">
      <nav className="breadcrumb">
        <Button icon="arrow_back" onClick={onBack}>Synthèse</Button>
      </nav>
      <header className="family-view-head">
        <span className="family-icon family-icon-large" aria-hidden="true"><Icon name={FAMILY_ICON[family.id] ?? 'analytics'} size={32} fill /></span>
        <div>
          <h2 className="headline">{family.title}</h2>
          <p className="muted">{family.question}</p>
        </div>
      </header>

      {chart && (
        <section className="card">
          <h3 className="card-title">{chart.title}</h3>
          {chart.render(company, exercise)}
        </section>
      )}

      <RatioList items={shown} exercise={exercise} company={company} onOpen={onOpen} onFill={onFill} />
      {hidden > 0 && <Button icon="expand_more" onClick={() => setAll(true)}>Afficher les {hidden} autres ratios</Button>}
      {all && essential.length > 0 && essential.length < members.length && <Button icon="expand_less" onClick={() => setAll(false)}>Ratios essentiels seulement</Button>}
    </div>
  )
}

// ---------------------------------------------------------------- tous les ratios
function AllRatios({ company, exercise, families, onOpen, onFill }: {
  company: Company; exercise: Exercise; families: Family[]; onOpen: (id: string) => void; onFill: (key: string | null, ratioId?: string) => void
}) {
  const [family, setFamily] = useState('all')
  const [state, setState] = useState<'all' | 'ok' | 'todo'>('all')
  const [query, setQuery] = useState('')

  const groups = useMemo(() => {
    const q = query.trim().toLowerCase()
    const keep = (m: RatioMeta) => {
      const status = exercise.ratios[m.id].status
      return (family === 'all' || m.famille === family)
        && (state === 'all' || (state === 'ok') === (status === 'ok'))
        && (!q || m.name.toLowerCase().includes(q) || m.id.toLowerCase().includes(q))
    }
    return families.map((f) => ({ family: f, items: sortRatios(company.catalog.filter((m) => m.famille === f.id && keep(m)), exercise) }))
      .filter((g) => g.items.length)
  }, [company.catalog, exercise, families, family, state, query])

  return (
    <div className="ratios-tab">
      <div className="filters">
        <label className="search-bar">
          <Icon name="search" />
          <input type="search" placeholder="Rechercher un ratio" value={query} onChange={(e) => setQuery(e.target.value)} />
        </label>
        <ButtonGroup label="État" value={state} onChange={setState}
          options={[{ value: 'all', label: 'Tous' }, { value: 'ok', label: 'Calculés' }, { value: 'todo', label: 'Non calculés' }]} />
      </div>
      <div className="chips" role="group" aria-label="Thème">
        <FilterChip selected={family === 'all'} onClick={() => setFamily('all')}>Tous les thèmes</FilterChip>
        {families.map((f) => <FilterChip key={f.id} selected={family === f.id} onClick={() => setFamily(f.id)}>{f.title}</FilterChip>)}
      </div>

      {groups.length === 0 && <p className="empty-line">Aucun ratio ne correspond à ces filtres.</p>}
      {groups.map((g) => (
        <section key={g.family.id}>
          <div className="section-head">
            <h2>{g.family.title}</h2>
            <span className="muted">{g.items.filter((m) => exercise.ratios[m.id].status === 'ok').length} / {g.items.length} calculés</span>
          </div>
          <RatioList items={g.items} exercise={exercise} company={company} onOpen={onOpen} onFill={onFill} />
        </section>
      ))}
    </div>
  )
}

// ---------------------------------------------------------------- liasse
const SECTIONS = [
  { key: 'actif', label: 'Actif' },
  { key: 'passif', label: 'Passif' },
  { key: 'compte_resultat', label: 'Résultat' },
  { key: 'annexes', label: 'Annexes' },
] as const

const LIMIT_ICON = { error: 'error', warning: 'warning', info: 'info' } as const

function LiasseTab({ exercise, onDelete, onFind }: { exercise: Exercise; onDelete: () => void; onFind: (t: PdfTarget) => void }) {
  const { glossary } = useGlossary()
  const unitOf = (key: string) => glossary?.terms[key]?.unit ?? 'eur'
  const [section, setSection] = useState<(typeof SECTIONS)[number]['key']>('actif')
  const [hideEmpty, setHideEmpty] = useState(true)
  const lines = Object.entries(exercise.liasse[section])
  const isEmpty = (l: (typeof lines)[number][1]) => section === 'actif' ? !l.brut && !l.amort && !l.net : !l.valeur
  const shown = hideEmpty ? lines.filter(([, l]) => !isEmpty(l)) : lines
  const cell = (v: number | null | undefined) => (v == null ? 'non lu' : euros(v))

  return (
    <div className="liasse-tab">
      <div className="card source">
        <span className="list-lead"><Icon name="description" /></span>
        <div>
          <strong>{exercise.fichier}</strong>
          <span className="muted">Montants lus dans ce PDF. En cas de doute, comparez avec le document.</span>
        </div>
        <a className="btn btn-tonal" href={api.pdfUrl(exercise.id)} target="_blank" rel="noreferrer"><Icon name="open_in_new" size={20} />Ouvrir le PDF</a>
        <Button variant="error" icon="delete" onClick={onDelete}>Retirer cet exercice</Button>
      </div>
      <div className="trace-grid">
        <section className="card trace-card">
          <h2 className="card-title"><Icon name="rule" size={20} />Limites de cette analyse</h2>
          <ul className="trace-list">
            {exercise.limites.map((l) => (
              <li key={l.texte} className={`trace-${l.niveau}`}><Icon name={LIMIT_ICON[l.niveau]} size={18} fill={l.niveau !== 'info'} /><span>{l.texte}</span></li>
            ))}
          </ul>
        </section>
        <section className="card trace-card">
          <h2 className="card-title"><Icon name="history" size={20} />Corrections faites à la main</h2>
          {exercise.overrides_history.length === 0
            ? <p className="muted">Aucune : toutes les valeurs viennent du PDF.</p>
            : (
              <ul className="trace-list">
                {exercise.overrides_history.map((h, i) => (
                  <li key={i}>
                    <Icon name={h.nouvelle == null ? 'remove_circle' : h.ancienne == null ? 'add_circle' : 'edit'} size={18} />
                    <span>
                      <strong><Term k={h.key} /></strong>{' : '}
                      {h.ancienne == null ? 'saisie' : <>{formatTerm(h.ancienne, unitOf(h.key))} → </>}
                      {h.nouvelle == null ? 'valeur retirée' : formatTerm(h.nouvelle, unitOf(h.key))}
                      <span className="trace-meta">{new Date(h.created_at).toLocaleString('fr-FR', { dateStyle: 'short', timeStyle: 'short' })}{h.motif && <> · {h.motif}</>}</span>
                    </span>
                  </li>
                ))}
              </ul>
            )}
        </section>
      </div>
      <div className="filters">
        <ButtonGroup label="Formulaire" value={section} onChange={setSection} options={SECTIONS.map((s) => ({ value: s.key, label: s.label }))} />
        <label className="switch">
          <input type="checkbox" role="switch" checked={hideEmpty} onChange={(e) => setHideEmpty(e.target.checked)} />
          <span className="switch-track" aria-hidden="true"><span className="switch-handle"><Icon name={hideEmpty ? 'check' : 'close'} size={16} /></span></span>
          Masquer les lignes vides
        </label>
      </div>
      <div className="table-wrap card">
        <table className="data">
          <thead>
            {section === 'actif'
              ? <tr><th>Code</th><th>Ligne</th><th className="num">Brut</th><th className="num">Amort. et dépréc.</th><th className="num">Net</th><th className="num">Dans le PDF</th></tr>
              : <tr><th>Code</th><th>Ligne</th><th className="num">Montant</th><th className="num">Dans le PDF</th></tr>}
          </thead>
          <tbody>
            {shown.length === 0 && <tr><td colSpan={6} className="muted">Toutes les lignes de ce formulaire sont vides.</td></tr>}
            {shown.map(([code, l]) => (
              <tr key={code} className={/^TOTAL|RÉSULTAT|BÉNÉFICE/.test(l.label) ? 'total' : ''}>
                <td><code>{code}</code></td>
                <td>{l.label}</td>
                {section === 'actif'
                  ? <><td className="num">{cell(l.brut)}</td><td className="num">{cell(l.amort)}</td><td className="num">{cell(l.net)}</td></>
                  : <td className="num">{section === 'annexes' && code === 'YP' && l.valeur != null ? l.valeur : cell(l.valeur)}</td>}
                <td className="num">{l.page
                  ? <FindInPdfButton compact page={l.page}
                    onClick={() => onFind({ exerciseId: exercise.id, section, code, title: `${code} · ${l.label}` })} />
                  : '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

// ---------------------------------------------------------------- hypothèses
function parseNumber(text: string): number | null {
  const clean = text.replace(/[\s  €%]/g, '').replace(',', '.')
  if (clean === '') return null
  return /^-?\d+(\.\d+)?$/.test(clean) ? Number(clean) : NaN
}

const show = (n: number | null | undefined) => (n == null ? '' : String(n).replace('.', ','))

function TextField({ label, suffix, help, error, value, onChange, inputRef, term, placeholder }: {
  label: string; suffix: string; help: string; error: string | null; value: string; onChange: (v: string) => void
  inputRef?: Ref<HTMLInputElement>; term?: string; placeholder?: string
}) {
  return (
    <div className={`field ${error ? 'invalid' : ''}`}>
      <div className="field-row">
        <label className="text-field">
          <span className="text-field-label">{label}</span>
          <span className="text-field-input">
            <input ref={inputRef} inputMode="decimal" value={value} placeholder={placeholder} aria-invalid={!!error}
              onChange={(e) => onChange(e.target.value)} />
            <span className="text-field-suffix">{suffix}</span>
          </span>
        </label>
        {term && <TermInfo k={term} />}
      </div>
      {error ? <span className="field-supporting field-error"><Icon name="error" size={16} fill />{error}</span> : <span className="field-supporting">{help}</span>}
    </div>
  )
}

// champs du plan de financement (SCRUM-106), enregistrés avec les autres hypothèses
const FINANCEMENT: { key: FinKey; label: string; unit: '€' | '%' | 'ans'; placeholder: string; help: string; error: string }[] = [
  { key: 'APPORT', label: 'Apport du repreneur', unit: '€', placeholder: '300 000', help: 'Fonds propres apportés.', error: 'Saisir un montant positif en euros.' },
  { key: 'DETTE_ACQ', label: 'Dette d’acquisition', unit: '€', placeholder: '600 000', help: 'Emprunt bancaire pour racheter les titres.', error: 'Saisir un montant positif en euros.' },
  { key: 'TAUX_DETTE', label: 'Taux de la dette', unit: '%', placeholder: '4,5', help: 'Taux annuel de l’emprunt.', error: 'Saisir un taux entre 0 et 100 %.' },
  { key: 'DUREE_DETTE', label: 'Durée de la dette', unit: 'ans', placeholder: '7', help: 'Remboursée par annuités constantes (7 ans si vide).', error: 'Saisir un nombre entier d’années, de 1 à 30.' },
  { key: 'CREDIT_VENDEUR', label: 'Crédit vendeur', unit: '€', placeholder: '0', help: 'Part du prix payée plus tard au cédant, sans intérêts.', error: 'Saisir un montant positif en euros.' },
  { key: 'DUREE_CV', label: 'Durée du crédit vendeur', unit: 'ans', placeholder: '2', help: 'Remboursé par parts égales (1 an si vide).', error: 'Saisir un nombre entier d’années, de 1 à 30.' },
  { key: 'BESOIN_BFR', label: 'BFR à financer', unit: '€', placeholder: '0', help: 'Trésorerie à apporter pour le cycle d’exploitation.', error: 'Saisir un montant positif en euros.' },
  { key: 'INVEST_REPRISE', label: 'Investissements à financer', unit: '€', placeholder: '0', help: 'Investissements prévus dès la reprise.', error: 'Saisir un montant positif en euros.' },
]

function ParamsTab({ company, focus, onChanged, notify }: {
  company: Company; focus: ParamKey | null; onChanged: (c: Company) => void; notify: (m: string, level?: 'error') => void
}) {
  const [prix, setPrix] = useState(show(company.params.PRIX))
  const [wacc, setWacc] = useState(show(company.params.WACC == null ? null : Math.round(company.params.WACC * 1e4) / 100))
  const [flows, setFlows] = useState<string[]>(company.params.FCF_PREV?.map(show) ?? [''])
  // taux saisi en %, montants en €, durées en années
  const [fin, setFin] = useState(() => Object.fromEntries(FINANCEMENT.map((f) => {
    const v = company.params[f.key]
    return [f.key, show(v == null ? null : f.unit === '%' ? Math.round(v * 1e4) / 100 : v)]
  })) as Record<FinKey, string>)
  const finN = Object.fromEntries(FINANCEMENT.map((f) => [f.key, parseNumber(fin[f.key])])) as Record<FinKey, number | null>
  const finErrors = Object.fromEntries(FINANCEMENT.map((f) => {
    const n = finN[f.key]
    const bad = Number.isNaN(n) || (n !== null && (n < 0 || (f.unit === '%' && n >= 100) || (f.unit === 'ans' && !(Number.isInteger(n) && n >= 1 && n <= 30))))
    return [f.key, bad ? f.error : null]
  })) as Record<FinKey, string | null>
  const [saving, setSaving] = useState(false)
  const [submitted, setSubmitted] = useState(false)
  const refs = { PRIX: useRef<HTMLInputElement>(null), WACC: useRef<HTMLInputElement>(null), FCF_PREV: useRef<HTMLInputElement>(null) }

  useEffect(() => {
    if (focus) refs[focus].current?.focus()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [focus])

  const prixN = parseNumber(prix)
  const waccN = parseNumber(wacc)
  const flowsN = flows.map(parseNumber)
  const filledFlows = flowsN.filter((f) => f !== null)
  const errors = {
    prix: Number.isNaN(prixN) ? 'Saisir un montant en euros, par exemple 900 000.' : prixN !== null && prixN <= 0 ? 'Le prix doit être strictement positif.' : null,
    wacc: Number.isNaN(waccN) ? 'Saisir un pourcentage, par exemple 10.' : waccN !== null && (waccN <= 0 || waccN >= 100) ? 'Le WACC doit être compris entre 0 % et 100 %.' : null,
    flows: flowsN.some((f) => Number.isNaN(f)) ? 'Chaque année doit être un montant en euros (négatif possible).'
      : flowsN.some((f, i) => f === null && flowsN.slice(i + 1).some((g) => g !== null)) ? 'Une année intermédiaire est vide : saisir 0 s’il n’y a pas de flux.' : null,
  }
  const valid = !errors.prix && !errors.wacc && !errors.flows && Object.values(finErrors).every((e) => !e)
  const err = (message: string | null) => (submitted ? message : null)

  const save = async (e: FormEvent) => {
    e.preventDefault()
    setSubmitted(true)
    if (!valid) return
    setSaving(true)
    try {
      onChanged(await api.patchCompany(company.id, {
        params: {
          PRIX: prixN, WACC: waccN === null ? null : waccN / 100, FCF_PREV: filledFlows.length ? (filledFlows as number[]) : null,
          ...(Object.fromEntries(FINANCEMENT.map((f) => [f.key, finN[f.key] === null ? null : f.unit === '%' ? finN[f.key]! / 100 : finN[f.key]])) as Record<FinKey, number | null>),
        },
      }))
      notify('Hypothèses enregistrées, ratios recalculés.')
    } catch (error) {
      notify(error instanceof ApiError ? error.message : 'Enregistrement impossible.', 'error')
    } finally {
      setSaving(false)
    }
  }

  return (
    <form className="params card" onSubmit={save} noValidate>
      <h2 className="card-title">Données à compléter</h2>
      <p className="muted">Ces informations ne figurent pas dans une liasse fiscale. Elles débloquent la valorisation et la création de valeur, pour tous les exercices de {company.name}.</p>

      <TextField label="Prix d’acquisition" suffix="€" term="PRIX" inputRef={refs.PRIX} value={prix} onChange={setPrix} placeholder="900 000"
        help="Prix demandé par le cédant (mémorandum)." error={err(errors.prix)} />
      <TextField label="Coût du capital (WACC)" suffix="%" term="WACC" inputRef={refs.WACC} value={wacc} onChange={setWacc} placeholder="10"
        help="Rendement attendu par le repreneur, à fixer avec le porteur du projet." error={err(errors.wacc)} />

      <fieldset className={`field ${err(errors.flows) ? 'invalid' : ''}`}>
        <legend className="field-legend">Free cash flows prévisionnels <TermInfo k="FCF_PREV" /></legend>
        <div className="flows">
          {flows.map((f, i) => (
            <label className="text-field flow" key={i}>
              <span className="text-field-label">Année {i + 1}</span>
              <span className="text-field-input">
                <input ref={i === 0 ? refs.FCF_PREV : undefined} inputMode="decimal" value={f} placeholder="0"
                  onChange={(e) => setFlows(flows.map((x, j) => (j === i ? e.target.value : x)))} />
                <span className="text-field-suffix">€</span>
                {flows.length > 1 && <IconButton icon="close" label={`Retirer l’année ${i + 1}`} onClick={() => setFlows(flows.filter((_, j) => j !== i))} />}
              </span>
            </label>
          ))}
          {flows.length < 30 && <Button variant="outlined" icon="add" onClick={() => setFlows([...flows, ''])}>Année</Button>}
        </div>
        {err(errors.flows)
          ? <span className="field-supporting field-error"><Icon name="error" size={16} fill />{errors.flows}</span>
          : <span className="field-supporting">Flux annuels attendus après la reprise, utilisés pour la VAN.</span>}
      </fieldset>

      <fieldset className="field">
        <legend className="field-legend">Plan de financement de la reprise</legend>
        {FINANCEMENT.map((f) => (
          <TextField key={f.key} label={f.label} suffix={f.unit} value={fin[f.key]} placeholder={f.placeholder}
            onChange={(v) => setFin({ ...fin, [f.key]: v })} help={f.help} error={err(finErrors[f.key])} />
        ))}
      </fieldset>

      <div className="form-actions">
        <Button variant="filled" type="submit" icon="check" disabled={saving}>{saving ? 'Enregistrement…' : 'Enregistrer et recalculer'}</Button>
        <Button disabled={saving} onClick={() => { setPrix(''); setWacc(''); setFlows(['']); setFin(Object.fromEntries(FINANCEMENT.map((f) => [f.key, ''])) as Record<FinKey, string>); setSubmitted(false) }}>Tout effacer</Button>
      </div>
    </form>
  )
}
