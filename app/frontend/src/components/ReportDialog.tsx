// Rapport financier rédigé par IA (SCRUM-100), présenté d'abord dans une fenêtre :
// verdict, points forts et de vigilance, analyse par thème, puis la liste de ce qu'il reste à faire.
// L'IA n'écrit aucun chiffre : elle cite des références ({{CA_2025}}) que l'on remplace ici par la valeur exacte,
// cliquable jusqu'à sa définition, son calcul et sa page dans la liasse.
import { Component, Fragment, useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { api, ApiError, type AiReport, type Company, type Exercise, type Glossary, type PdfTarget, type Rating, type ReportRef, type ScoreClass } from '../api'
import { eurosCompact } from '../format'
import { FormulaTree, GlossaryProvider, ReadableFormula } from './Glossary'
import { FindInPdfButton } from './PdfFind'
import { Banner, Button, ButtonGroup, Icon, IconButton, Modal, RatingChip } from './ui'

// un rapport par entreprise, gardé le temps de la session : rouvrir la fenêtre ne relance pas d'appel payant
const cache = new Map<number, AiReport>()
// demande en cours par entreprise : un second montage (mode strict de React) ne relance pas d'appel
const pending = new Map<number, Promise<AiReport>>()

/** Réponse inattendue du serveur : le plus souvent, un serveur lancé avant la mise à jour du code. */
class FormatError extends Error {}

function checkReport(report: AiReport): AiReport {
  if (!report?.rapport || !report.controle || !report.references) {
    throw new FormatError('Le serveur a répondu dans un ancien format : il tourne encore sur une version précédente. '
      + 'Arrêtez-le (Ctrl+C) puis relancez « bash app/run.sh ».')
  }
  return report
}

function fetchReport(companyId: number, force: boolean): Promise<AiReport> {
  const current = pending.get(companyId)
  if (current && !force) return current
  const request = api.rapport(companyId)
    .then((report) => { cache.set(companyId, checkReport(report)); return report })
    .finally(() => { if (pending.get(companyId) === request) pending.delete(companyId) })
  pending.set(companyId, request)
  return request
}

const REF = /\{\{\s*([A-Za-z0-9_.]+)\s*\}\}/g
const CLASS_TONE: Record<ScoreClass, Rating> = { A: 'good', B: 'good', C: 'medium', D: 'bad', E: 'bad' }

const NATURE = {
  donnee: 'Donnée de la liasse', agregat: 'Agrégat calculé', ratio: 'Ratio', score: 'Score du moteur', famille: 'Note de famille',
} as const

const GRAVITE = {
  critique: { label: 'Critique', icon: 'error' },
  majeur: { label: 'Majeur', icon: 'warning' },
  attention: { label: 'À surveiller', icon: 'visibility' },
} as const

const TENDANCE = {
  amelioration: { label: 'En amélioration', icon: 'trending_up', tone: 'good' },
  stable: { label: 'Stable', icon: 'trending_flat', tone: 'neutral' },
  degradation: { label: 'En dégradation', icon: 'trending_down', tone: 'bad' },
  contraste: { label: 'Contrasté', icon: 'swap_vert', tone: 'medium' },
} as const

const THEME_ICON: Record<string, string> = {
  'Activité et marges': 'storefront', 'Rentabilité et cash': 'payments',
  'Structure financière': 'account_balance', 'Trésorerie et BFR': 'water_drop',
}

// formules des chiffres qui ne sont pas dans le glossaire
const FORMULE: Record<string, string> = { TRESO_NETTE: 'TRESO - CBC' }

const STEPS = ['Rassemblement des chiffres vérifiés', 'Rédaction par l’IA', 'Contrôle de chaque chiffre']

type Todo = 'questions' | 'documents' | 'actions'

export function ReportDialog({ company, glossary, onClose, onShowInPdf, onOpenRatio }: {
  company: Company
  glossary: Glossary | null
  onClose: () => void
  onShowInPdf: (target: PdfTarget) => void
  onOpenRatio: (exerciseId: number, ratioId: string) => void
}) {
  const [data, setData] = useState<AiReport | null>(() => cache.get(company.id) ?? null)
  const [error, setError] = useState<string | null>(null)
  const [step, setStep] = useState(0)
  const [fact, setFact] = useState<{ ref: ReportRef; anchor: HTMLElement } | null>(null)
  const [todo, setTodo] = useState<Todo>('questions')
  const [done, setDone] = useState<Record<string, boolean>>({})

  // rédaction ; l'état de départ (vide) est celui du composant à l'ouverture, ou remis par generate
  const write = useCallback((force: boolean) => {
    const timer = setTimeout(() => setStep(1), 700)
    return fetchReport(company.id, force)
      .then(
        (report) => { setStep(2); setData(report) },
        (err) => { setError(err instanceof ApiError || err instanceof FormatError ? err.message : 'Rapport impossible à générer.') },
      )
      .finally(() => clearTimeout(timer))
  }, [company.id])

  const generate = (force = false) => {
    setData(null)
    setError(null)
    setStep(0)
    setDone({})
    void write(force)
  }

  useEffect(() => {
    if (!cache.has(company.id)) void write(false)
  }, [company.id, write])

  const tone: Rating | null = useMemo(() => {
    const classe = company.resume?.score_global?.classe ?? company.exercises[company.exercises.length - 1]?.score.classe
    return classe ? CLASS_TONE[classe] : null
  }, [company])

  const openFact = useCallback((ref: ReportRef, anchor: HTMLElement) => setFact({ ref, anchor }), [])
  const rich = (text: string) => <RichText text={text} refs={data?.references ?? {}} onFact={openFact} />

  const [pdfBusy, setPdfBusy] = useState(false)
  const [pdfError, setPdfError] = useState<string | null>(null)
  const save = (blob: Blob, filename: string) => {
    const link = document.createElement('a')
    link.href = URL.createObjectURL(blob)
    link.download = filename
    link.click()
    setTimeout(() => URL.revokeObjectURL(link.href), 1000)
  }
  const downloadMarkdown = () => data && save(new Blob([data.markdown], { type: 'text/markdown;charset=utf-8' }), data.filename)
  const downloadPdf = async () => {
    if (!data) return
    setPdfBusy(true)
    setPdfError(null)
    try {
      save(await api.rapportPdf(company.id, data), data.filename.replace(/\.md$/, '.pdf'))
    } catch (err) {
      setPdfError(err instanceof ApiError ? err.message : 'Création du PDF impossible.')
    } finally {
      setPdfBusy(false)
    }
  }

  const r = data?.rapport
  const lists: Record<Todo, string[]> = {
    questions: r?.questions_cedant ?? [], documents: r?.documents_a_demander ?? [], actions: r?.prochaines_actions ?? [],
  }
  const anomalies = data ? data.controle.references_inconnues.length + data.controle.nombres_non_verifies.length : 0

  return (
    <Modal kind="dialog" className="report-dialog" onClose={onClose}
      headline={<span className="report-kicker"><Icon name="auto_awesome" size={18} />Rapport financier · rédigé par IA</span>}
      title={company.name}
      footer={data && (
        <>
          <Button icon="refresh" onClick={() => generate(true)}>Régénérer</Button>
          <span className="report-foot-space" />
          <Button variant="outlined" icon="description" onClick={downloadMarkdown} title="Texte brut, pour le retravailler">Markdown</Button>
          <Button variant="filled" icon={pdfBusy ? 'hourglass_top' : 'picture_as_pdf'} onClick={downloadPdf} disabled={pdfBusy}>
            {pdfBusy ? 'Création du PDF…' : 'Télécharger le PDF'}
          </Button>
        </>
      )}>
      {!data && !error && <ReportLoading step={step} />}
      {error && <ReportError message={error} onRetry={() => generate(true)} />}

      {data && r && (
        <ReportBoundary onRetry={() => generate(true)}>
        <div className="report">
          <section className={`report-hero ${tone ? `report-hero-${tone}` : ''}`}>
            <div className="report-hero-text">
              <span className="report-label">Verdict</span>
              <h3 className="report-verdict">{rich(r.titre)}</h3>
              <p className="report-synthese">{rich(r.synthese)}</p>
            </div>
            <dl className="report-facts">
              {data.references.SCORE_GLOBAL && (
                <div><dt>Score global</dt><dd><FactChip refData={data.references.SCORE_GLOBAL} onOpen={openFact} big /></dd></div>
              )}
              <div><dt>Recommandation</dt><dd className="report-reco">{data.recommandation}</dd></div>
              {data.references.CONFIANCE && (
                <div><dt>Confidence Score</dt><dd><FactChip refData={data.references.CONFIANCE} onOpen={openFact} /></dd></div>
              )}
              <div><dt>Exercices</dt><dd>{data.exercices.join(' · ')}</dd></div>
            </dl>
          </section>

          {pdfError && <Banner level="error">{pdfError}</Banner>}

          {anomalies > 0 && (
            <Banner level="warning">
              Le contrôle a relevé {anomalies === 1 ? 'un élément' : `${anomalies} éléments`} à vérifier :
              {data.controle.references_inconnues.length > 0 && <> références inconnues ({data.controle.references_inconnues.join(', ')})</>}
              {data.controle.nombres_non_verifies.length > 0 && <> nombres écrits par l’IA au lieu d’être cités, donc non reliés à leur source ({data.controle.nombres_non_verifies.join(', ')})</>}.
            </Banner>
          )}

          <p className="report-hint">
            <Icon name="touch_app" size={20} />
            Chaque chiffre souligné vient du moteur, pas de l’IA : cliquez dessus pour voir sa définition, son calcul et la page de la liasse où il se lit.
          </p>

          <div className="report-columns">
            <section className="report-card">
              <h4 className="report-h"><Icon name="verified" fill size={22} />Points forts</h4>
              <ul className="report-points">
                {r.points_forts.map((p, i) => (
                  <li key={i} className="report-point report-point-good">
                    <Icon name="check_circle" fill size={20} />
                    <div><strong>{rich(p.titre)}</strong><p>{rich(p.detail)}</p></div>
                  </li>
                ))}
              </ul>
            </section>
            <section className="report-card">
              <h4 className="report-h"><Icon name="report" fill size={22} />Points de vigilance</h4>
              <ul className="report-points">
                {r.points_de_vigilance.map((p, i) => {
                  const g = GRAVITE[p.gravite] ?? GRAVITE.attention
                  return (
                    <li key={i} className={`report-point report-risk report-risk-${p.gravite}`}>
                      <Icon name={g.icon} fill size={20} />
                      <div>
                        <span className="report-risk-head"><strong>{rich(p.titre)}</strong><span className="report-sev">{g.label}</span></span>
                        <p>{rich(p.detail)}</p>
                      </div>
                    </li>
                  )
                })}
              </ul>
            </section>
          </div>

          <section>
            <h4 className="report-h"><Icon name="insights" size={22} />Analyse par thème</h4>
            <div className="report-themes">
              {r.analyse.map((t, i) => {
                const tr = TENDANCE[t.tendance] ?? TENDANCE.stable
                return (
                  <article key={i} className="report-theme">
                    <header>
                      <span className="report-theme-icon"><Icon name={THEME_ICON[t.theme] ?? 'analytics'} size={22} /></span>
                      <h5>{t.theme}</h5>
                      <span className={`report-trend report-trend-${tr.tone}`}><Icon name={tr.icon} size={18} />{tr.label}</span>
                    </header>
                    <p>{rich(t.analyse)}</p>
                  </article>
                )
              })}
            </div>
          </section>

          <section className="report-card report-todo">
            <div className="report-todo-head">
              <h4 className="report-h"><Icon name="checklist" size={22} />Préparer la suite</h4>
              <ButtonGroup label="Liste" value={todo} onChange={setTodo} options={[
                { value: 'questions', label: `Questions au cédant · ${lists.questions.length}` },
                { value: 'documents', label: `Documents · ${lists.documents.length}` },
                { value: 'actions', label: `Actions · ${lists.actions.length}` },
              ]} />
            </div>
            <Progress done={lists[todo].filter((_, i) => done[`${todo}-${i}`]).length} total={lists[todo].length} />
            <ul className="report-checklist">
              {lists[todo].map((item, i) => {
                const key = `${todo}-${i}`
                return (
                  <li key={key} className={done[key] ? 'done' : ''}>
                    <label>
                      <input type="checkbox" checked={!!done[key]} onChange={() => setDone({ ...done, [key]: !done[key] })} />
                      <span className="report-check" aria-hidden="true"><Icon name="check" size={18} /></span>
                      {todo === 'actions' && <span className="report-step">{i + 1}</span>}
                      <span className="report-check-text">{rich(item)}</span>
                    </label>
                  </li>
                )
              })}
            </ul>
          </section>

          <p className="report-foot-note">
            Rédigé par <strong>{data.modele}</strong> le {dateHeure(data.genere_le)} à partir des seuls calculs du moteur VALEXIA.
            L’IA interprète, elle ne calcule pas : relisez le rapport avant de le transmettre.
          </p>
        </div>
        </ReportBoundary>
      )}

      {fact && data && (
        <ReportBoundary onRetry={() => setFact(null)}>
          <FactPopover refData={fact.ref} anchor={fact.anchor} company={company} glossary={glossary}
            onClose={() => setFact(null)}
            onShowInPdf={(t) => { setFact(null); onShowInPdf(t) }}
            onOpenRatio={(exerciseId, id) => { setFact(null); onOpenRatio(exerciseId, id) }} />
        </ReportBoundary>
      )}
    </Modal>
  )
}

// une erreur d'affichage du rapport reste dans la fenêtre, au lieu de vider toute la page
class ReportBoundary extends Component<{ children: ReactNode; onRetry: () => void }, { error: Error | null }> {
  state: { error: Error | null } = { error: null }

  static getDerivedStateFromError(error: Error) {
    return { error }
  }

  render() {
    if (!this.state.error) return this.props.children
    return (
      <Banner level="error" action={<Button icon="refresh" onClick={() => { this.setState({ error: null }); this.props.onRetry() }}>Réessayer</Button>}>
        Affichage du rapport impossible ({this.state.error.message}).
      </Banner>
    )
  }
}

// ---------------------------------------------------------------- texte avec chiffres cliquables

function RichText({ text, refs, onFact }: { text: string; refs: Record<string, ReportRef>; onFact: (ref: ReportRef, anchor: HTMLElement) => void }) {
  const parts: ReactNode[] = []
  let last = 0
  for (const m of text.matchAll(REF)) {
    if (m.index > last) parts.push(text.slice(last, m.index))
    const ref = refs[m[1]]
    parts.push(ref
      ? <FactChip key={m.index} refData={ref} onOpen={onFact} />
      : <span key={m.index} className="fact fact-unknown" title={`Référence inconnue : ${m[1]}`}>donnée inconnue</span>)
    last = m.index + m[0].length
  }
  if (last < text.length) parts.push(text.slice(last))
  return <>{parts.map((p, i) => <Fragment key={i}>{p}</Fragment>)}</>
}

function chipText(ref: ReportRef): string {
  if (ref.nature === 'score' || ref.nature === 'famille') return ref.valeur
  return ref.unite === 'eur' ? eurosCompact(ref.brut) : ref.valeur
}

function FactChip({ refData, onOpen, big = false }: { refData: ReportRef; onOpen: (ref: ReportRef, anchor: HTMLElement) => void; big?: boolean }) {
  const source = refData.page ? ` · liasse page ${refData.page}` : ''
  return (
    <button type="button" className={`fact fact-${refData.nature} ${refData.appreciation ? `fact-${refData.appreciation}` : ''} ${big ? 'fact-big' : ''}`}
      title={`${refData.libelle}${refData.exercice ? ` ${refData.exercice}` : ''} : ${refData.valeur}${source}`}
      aria-haspopup="dialog" onClick={(e) => { e.stopPropagation(); onOpen(refData, e.currentTarget) }}>
      {chipText(refData)}
      {refData.page != null && <Icon name="find_in_page" size={14} />}
    </button>
  )
}

// ---------------------------------------------------------------- d'où vient ce chiffre

function FactPopover({ refData, anchor, company, glossary, onClose, onShowInPdf, onOpenRatio }: {
  refData: ReportRef; anchor: HTMLElement; company: Company; glossary: Glossary | null
  onClose: () => void; onShowInPdf: (t: PdfTarget) => void; onOpenRatio: (exerciseId: number, id: string) => void
}) {
  const ref = useRef<HTMLDivElement>(null)
  const [pos, setPos] = useState<{ top: number; left: number } | null>(null)
  const exercise: Exercise | undefined = company.exercises.find((e) => e.id === refData.exercise_id)
  const term = glossary?.terms[refData.cle]
  const formula = FORMULE[refData.cle] ?? term?.formula
  const title = `${refData.libelle}${refData.exercice ? ` ${refData.exercice}` : ''}`

  useLayoutEffect(() => {
    const place = () => {
      const a = anchor.getBoundingClientRect()
      const el = ref.current
      if (!el) return
      const below = a.bottom + 8 + el.offsetHeight <= window.innerHeight - 8
      setPos({
        top: below ? a.bottom + 8 : Math.max(8, a.top - 8 - el.offsetHeight),
        left: Math.min(Math.max(8, a.left), window.innerWidth - el.offsetWidth - 8),
      })
    }
    place()
    window.addEventListener('resize', place)
    window.addEventListener('scroll', place, true)
    return () => { window.removeEventListener('resize', place); window.removeEventListener('scroll', place, true) }
  }, [anchor, refData])

  useEffect(() => {
    // Échap ferme l'info-bulle seule, pas la fenêtre du rapport
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') { e.stopPropagation(); onClose() } }
    const onDown = (e: MouseEvent) => {
      const target = e.target as Node
      if (!ref.current?.contains(target) && !anchor.contains(target)) onClose()
    }
    window.addEventListener('keydown', onKey, true)
    window.addEventListener('mousedown', onDown)
    return () => { window.removeEventListener('keydown', onKey, true); window.removeEventListener('mousedown', onDown) }
  }, [anchor, onClose])

  useEffect(() => { ref.current?.focus() }, [refData])

  return (
    <div ref={ref} className="rich-tooltip fact-popover" role="dialog" aria-label={title} tabIndex={-1}
      style={pos ? { top: pos.top, left: pos.left } : { visibility: 'hidden', top: 0, left: 0 }}>
      <div className="rt-head">
        <div className="rt-title">
          <span className="rt-kind">{NATURE[refData.nature]}</span>
          <strong>{title}</strong>
        </div>
        <IconButton icon="close" label="Fermer" onClick={onClose} />
      </div>
      <div className="rt-value">
        <span className="rt-value-num">{refData.valeur}</span>
        {refData.appreciation && <RatingChip rating={refData.appreciation} compact />}
      </div>
      {term?.definition && <p className="rt-text">{term.definition}</p>}

      {refData.nature === 'donnee' && (
        <div className="fact-source">
          <span className="rt-row-label">Source</span>
          <span>{term?.liasse ? `Liasse fiscale, ${term.liasse}` : 'Liasse fiscale'}{exercise ? ` · ${exercise.fichier}` : ''}</span>
          {refData.page != null && refData.pdf_exercise != null
            ? <FindInPdfButton page={refData.page} onClick={() => onShowInPdf({ exerciseId: refData.pdf_exercise!, key: refData.cle, title })} />
            : <span className="muted">Page non repérée dans le PDF.</span>}
        </div>
      )}

      {(refData.nature === 'agregat' || refData.nature === 'ratio') && formula && exercise && glossary && (
        <div className="fact-calc">
          <span className="rt-row-label">Calcul</span>
          {/* le calcul de cet exercice-là, chaque donnée de la liasse pouvant s'ouvrir dans son PDF */}
          <GlossaryProvider glossary={glossary} exercise={exercise} catalog={company.catalog}
            onOpenRatio={(id) => onOpenRatio(exercise.id, id)} onEditParam={() => {}} onShowInPdf={onShowInPdf}>
            {formula.length <= 50
              ? <p className="tree-formula">= <ReadableFormula formula={formula} /></p>
              : (
                <details className="fact-formula">
                  <summary>Formule complète</summary>
                  <p className="tree-formula">= <ReadableFormula formula={formula} /></p>
                </details>
              )}
            <FormulaTree formula={formula} />
          </GlossaryProvider>
        </div>
      )}
      {refData.cle === 'EBE_RETRAITE' && (
        <p className="rt-text">EBE comptable corrigé des retraitements validés (onglet « EBE retraité »).</p>
      )}
      {(refData.nature === 'score' || refData.nature === 'famille') && (
        <p className="rt-text">
          {refData.cle === 'CONFIANCE'
            ? 'Fiabilité de l’analyse : complétude des données, qualité de l’extraction, cohérence comptable et actualité.'
            : 'Note calculée par le moteur VALEXIA à partir des ratios, selon des paramètres versionnés. Le détail est dans la carte VALEXIA Score.'}
        </p>
      )}

      {refData.nature === 'ratio' && exercise && (
        <div className="rt-actions">
          <Button onClick={() => onOpenRatio(exercise.id, refData.cle)}>Voir le détail du ratio</Button>
        </div>
      )}
    </div>
  )
}

// ---------------------------------------------------------------- chargement, erreur, progression

function ReportLoading({ step }: { step: number }) {
  return (
    <div className="report-loading" role="status">
      <span className="report-loading-shape" aria-hidden="true"><Icon name="auto_awesome" size={40} /></span>
      <h3>Rédaction du rapport</h3>
      <p className="muted">L’IA lit le diagnostic du moteur et rédige son analyse. Cela prend en général de 10 à 60 secondes.</p>
      <ol className="report-steps">
        {STEPS.map((s, i) => (
          <li key={s} className={i < step ? 'done' : i === step ? 'active' : ''}>
            <span className="report-step-dot">{i < step ? <Icon name="check" size={16} /> : i + 1}</span>{s}
          </li>
        ))}
      </ol>
    </div>
  )
}

function ReportError({ message, onRetry }: { message: string; onRetry: () => void }) {
  const config = /VALEXIA_LLM|introuvable|Clé API/.test(message)
  return (
    <div className="report-error">
      <Banner level="error" action={<Button onClick={onRetry} icon="refresh">Réessayer</Button>}>{message}</Banner>
      {config && (
        <div className="report-config">
          <p>Le rapport utilise le modèle de langage de votre choix. Avant de lancer l’interface :</p>
          <pre><code>{'export VALEXIA_LLM_MODEL="groq/openai/gpt-oss-120b"   # fournisseur/modèle\nexport VALEXIA_LLM_API_KEY="…"                        # clé du fournisseur\nbash app/run.sh'}</code></pre>
          <p className="muted">Fournisseurs : anthropic, openai, mistral, gemini, groq, openrouter, deepseek, ollama (local, sans clé).</p>
        </div>
      )}
    </div>
  )
}

function Progress({ done, total }: { done: number; total: number }) {
  if (!total) return <p className="muted">Rien à signaler.</p>
  return (
    <div className="report-progress">
      <span className="report-progress-bar"><span style={{ width: `${(done / total) * 100}%` }} /></span>
      <span>{done} / {total} traité{done > 1 ? 's' : ''}</span>
    </div>
  )
}

function dateHeure(iso: string): string {
  const d = new Date(iso)
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleString('fr-FR', { dateStyle: 'long', timeStyle: 'short' })
}
