// Glossaire cliquable : tout terme financier ouvre une info-bulle enrichie M3 (définition, valeur, calcul, lecture).
import { createContext, useCallback, useContext, useEffect, useLayoutEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import type { Exercise, Glossary, PdfTarget, RatioMeta, Term as TermData, ValueSource } from '../api'
import { formatRatio, formatTerm } from '../format'
import { FindInPdfButton } from './PdfFind'
import { Button, Icon, IconButton, RatingChip } from './ui'

const KIND = { donnee: 'Donnée de la liasse', agregat: 'Agrégat calculé', parametre: 'Paramètre d’analyse', ratio: 'Ratio' }
const SENSE = { up: 'Plus élevé = mieux', down: 'Plus bas = mieux', neutral: 'À interpréter selon le contexte' }

interface GlossaryApi {
  glossary: Glossary | null
  exercise: Exercise | null
  catalog: RatioMeta[]
  open: (key: string, anchor: HTMLElement) => void
  onOpenRatio: (id: string) => void
  onEditParam: (key: string) => void
  onShowInPdf: (target: PdfTarget) => void
}

const Ctx = createContext<GlossaryApi | null>(null)

export function useGlossary() {
  const ctx = useContext(Ctx)
  if (!ctx) throw new Error('useGlossary hors de GlossaryProvider')
  return ctx
}

// ---------------------------------------------------------------- formules
const TOKEN = /R\d{2}\.\d+|[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*/g

export type FormulaPart = { text: string } | { key: string }

/** Découpe une formule du catalogue en texte et en termes connus du glossaire. */
export function parseFormula(formula: string, glossary: Glossary): FormulaPart[] {
  const parts: FormulaPart[] = []
  let last = 0
  for (const match of formula.matchAll(TOKEN)) {
    if (!glossary.terms[match[0]]) continue
    if (match.index > last) parts.push({ text: formula.slice(last, match.index) })
    parts.push({ key: match[0] })
    last = match.index + match[0].length
  }
  if (last < formula.length) parts.push({ text: formula.slice(last) })
  return parts.map((p) => ('text' in p ? { text: p.text.replace(/ \/ /g, ' ÷ ').replace(/_t\b/g, '') } : p))
}

export function formulaKeys(formula: string | undefined, glossary: Glossary): string[] {
  if (!formula) return []
  return [...new Set(parseFormula(formula, glossary).flatMap((p) => ('key' in p ? [p.key] : [])))]
}

/** La formule écrite avec les noms en clair, chaque nom étant cliquable. */
export function ReadableFormula({ formula }: { formula: string }) {
  const { glossary } = useGlossary()
  if (!glossary) return <code>{formula}</code>
  return (
    <span className="formula">
      {parseFormula(formula, glossary).map((p, i) =>
        'key' in p ? <Term key={i} k={p.key} /> : <span key={i} className="formula-op">{p.text}</span>)}
    </span>
  )
}

export function termValue(key: string, exercise: Exercise | null, glossary: Glossary): { value: ValueSource['value']; text: string; source?: ValueSource } {
  const term = glossary.terms[key]
  if (!exercise || !term) return { value: null, text: '—' }
  if (term.kind === 'ratio') {
    const r = exercise.ratios[key]
    return { value: r?.value ?? null, text: r?.value == null ? '—' : formatRatio(r.value, term.unit as never) }
  }
  const source = exercise.values[key]
  return { value: source?.value ?? null, text: formatTerm(source?.value, term.unit), source }
}

function sourceText(term: TermData, source?: ValueSource): string | null {
  if (term.kind === 'donnee') {
    if (source?.note) return source.note
    return term.liasse ? `Liasse ${term.liasse}` : null
  }
  if (term.kind === 'parametre') return term.saisissable ? 'Saisi dans Hypothèses' : 'Hypothèse par défaut'
  return null
}

/** Décomposition d'un calcul : chaque terme affiche sa valeur et peut se déplier jusqu'à la ligne de liasse. */
export function FormulaTree({ formula, depth = 0 }: { formula: string; depth?: number }) {
  const { glossary } = useGlossary()
  if (!glossary) return null
  const keys = formulaKeys(formula, glossary)
  if (keys.length === 0) return null
  return (
    <ul className={`tree ${depth === 0 ? 'tree-root' : ''}`}>
      {keys.map((k) => <TreeRow key={k} k={k} depth={depth} />)}
    </ul>
  )
}

function TreeRow({ k, depth }: { k: string; depth: number }) {
  const { glossary, exercise, onShowInPdf } = useGlossary()
  const [open, setOpen] = useState(false)
  const term = glossary!.terms[k]
  const { text, source } = termValue(k, exercise, glossary!)
  const expandable = (term.kind === 'agregat' || term.kind === 'ratio') && !!term.formula && depth < 6
    && formulaKeys(term.formula, glossary!).length > 0
  const origin = sourceText(term, source)
  return (
    <li className={`tree-row ${open ? 'open' : ''}`}>
      <div className="tree-line">
        {expandable
          ? <IconButton icon="chevron_right" label={open ? `Replier ${term.label}` : `Déplier ${term.label}`} className={`tree-toggle ${open ? 'on' : ''}`} onClick={() => setOpen(!open)} aria-expanded={open} />
          : <span className="tree-leaf" aria-hidden="true" />}
        <span className="tree-label"><Term k={k} />{origin && <span className="tree-source">{origin}</span>}
          {source?.page != null && source.pdf_exercise != null && (
            <FindInPdfButton page={source.page}
              onClick={() => onShowInPdf({ exerciseId: source.pdf_exercise!, key: k, title: term.label })} />
          )}</span>
        <span className="tree-value">{text}</span>
      </div>
      {open && term.formula && (
        <div className="tree-children">
          <p className="tree-formula">= <ReadableFormula formula={term.formula} /></p>
          <FormulaTree formula={term.formula} depth={depth + 1} />
        </div>
      )}
    </li>
  )
}

// ---------------------------------------------------------------- terme cliquable
export function Term({ k, children, className = '' }: { k: string; children?: ReactNode; className?: string }) {
  const { glossary, open } = useGlossary()
  const term = glossary?.terms[k]
  if (!term) return <span className={className}>{children ?? k}</span>
  return (
    <button type="button" className={`term ${className}`} aria-haspopup="dialog"
      onClick={(e) => { e.stopPropagation(); open(k, e.currentTarget) }}>
      {children ?? term.label}
    </button>
  )
}

/** Bouton « i » pour les endroits où le libellé n'est pas cliquable (champ de saisie, titre de carte). */
export function TermInfo({ k }: { k: string }) {
  const { glossary, open } = useGlossary()
  const term = glossary?.terms[k]
  if (!term) return null
  return (
    <button type="button" className="term-info" aria-label={`Définition : ${term.label}`} title="Définition"
      onClick={(e) => { e.stopPropagation(); open(k, e.currentTarget) }}>
      <Icon name="info" size={18} />
    </button>
  )
}

// ---------------------------------------------------------------- info-bulle enrichie
function RichTooltip({ stack, anchor, onPush, onBack, onClose }: {
  stack: string[]; anchor: HTMLElement; onPush: (k: string) => void; onBack: () => void; onClose: () => void
}) {
  const api = useGlossary()
  const { glossary, exercise, catalog } = api
  const ref = useRef<HTMLDivElement>(null)
  const [pos, setPos] = useState<{ top: number; left: number } | null>(null)
  const key = stack[stack.length - 1]
  const term = glossary!.terms[key]
  const meta = catalog.find((m) => m.id === key)
  const { text, source } = termValue(key, exercise, glossary!)
  const rating = term.kind === 'ratio' ? exercise?.ratios[key]?.rating : null
  const origin = sourceText(term, source)

  useLayoutEffect(() => {
    const place = () => {
      const a = anchor.getBoundingClientRect()
      const el = ref.current
      if (!el) return
      const w = el.offsetWidth
      const h = el.offsetHeight
      const below = a.bottom + 8 + h <= window.innerHeight - 8
      const top = below ? a.bottom + 8 : Math.max(8, a.top - 8 - h)
      const left = Math.min(Math.max(8, a.left), window.innerWidth - w - 8)
      setPos({ top, left })
    }
    place()
    window.addEventListener('resize', place)
    window.addEventListener('scroll', place, true)
    return () => { window.removeEventListener('resize', place); window.removeEventListener('scroll', place, true) }
  }, [anchor, key])

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') { e.stopPropagation(); onClose() } }
    const onDown = (e: MouseEvent) => {
      const target = e.target as Node
      if (!ref.current?.contains(target) && !anchor.contains(target)) onClose()
    }
    window.addEventListener('keydown', onKey, true)
    window.addEventListener('mousedown', onDown)
    return () => { window.removeEventListener('keydown', onKey, true); window.removeEventListener('mousedown', onDown) }
  }, [anchor, onClose])

  useEffect(() => { ref.current?.focus() }, [key])

  return (
    <div ref={ref} className="rich-tooltip" role="dialog" aria-label={term.label} tabIndex={-1}
      style={pos ? { top: pos.top, left: pos.left } : { visibility: 'hidden', top: 0, left: 0 }}>
      <div className="rt-head">
        {stack.length > 1 && <IconButton icon="arrow_back" label="Terme précédent" onClick={onBack} />}
        <div className="rt-title">
          <span className="rt-kind">{KIND[term.kind]}</span>
          <strong>{term.label}</strong>
        </div>
        <IconButton icon="close" label="Fermer" onClick={onClose} />
      </div>
      {term.definition && <p className="rt-text">{term.definition}</p>}

      {exercise && (
        <div className="rt-value">
          <span className="rt-value-label">{exercise.exercice}</span>
          <span className="rt-value-num">{text}</span>
          {rating && <RatingChip rating={rating} compact />}
        </div>
      )}

      {term.formula && (
        <div className="rt-row">
          <span className="rt-row-label">Calcul</span>
          <span className="rt-formula">
            {parseFormula(term.formula, glossary!).map((p, i) => 'key' in p
              ? <button key={i} type="button" className="term" onClick={() => onPush(p.key)}>{glossary!.terms[p.key].label}</button>
              : <span key={i} className="formula-op">{p.text}</span>)}
          </span>
        </div>
      )}
      {origin && <div className="rt-row"><span className="rt-row-label">Source</span><span>{origin}</span></div>}
      {meta && (
        <div className="rt-row">
          <span className="rt-row-label">Lecture</span>
          <span>{SENSE[meta.sense]}{meta.benchmark ? ` · repère : ${meta.benchmark}` : ''}</span>
        </div>
      )}

      {(term.kind === 'ratio' || term.saisissable) && (
        <div className="rt-actions">
          {term.kind === 'ratio' && <Button onClick={() => { onClose(); api.onOpenRatio(key) }}>Voir le détail</Button>}
          {term.saisissable && <Button onClick={() => { onClose(); api.onEditParam(key) }}>Modifier</Button>}
        </div>
      )}
    </div>
  )
}

export function GlossaryProvider({ glossary, exercise, catalog, onOpenRatio, onEditParam, onShowInPdf, children }: {
  glossary: Glossary | null; exercise: Exercise | null; catalog: RatioMeta[]
  onOpenRatio: (id: string) => void; onEditParam: (key: string) => void; onShowInPdf: (target: PdfTarget) => void
  children: ReactNode
}) {
  const [state, setState] = useState<{ stack: string[]; anchor: HTMLElement } | null>(null)
  const open = useCallback((key: string, anchor: HTMLElement) => setState({ stack: [key], anchor }), [])
  const close = useCallback(() => {
    setState((s) => { if (s?.anchor.isConnected) s.anchor.focus(); return null })
  }, [])
  const api = useMemo(() => ({ glossary, exercise, catalog, open, onOpenRatio, onEditParam, onShowInPdf }),
    [glossary, exercise, catalog, open, onOpenRatio, onEditParam, onShowInPdf])
  return (
    <Ctx.Provider value={api}>
      {children}
      {state && glossary && glossary.terms[state.stack[state.stack.length - 1]] && (
        <RichTooltip stack={state.stack} anchor={state.anchor} onClose={close}
          onPush={(k) => setState({ ...state, stack: [...state.stack, k] })}
          onBack={() => setState({ ...state, stack: state.stack.slice(0, -1) })} />
      )}
    </Ctx.Provider>
  )
}
