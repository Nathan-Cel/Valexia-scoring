// Donnée manquante : où la chercher dans le PDF (rapprochement par distance de Levenshtein) et saisie à la main.
import { useEffect, useState, type FormEvent } from 'react'
import { api, ApiError, type Company, type Exercise, type LocateResult, type RatioValue } from '../api'
import { euros, formatTerm, percent } from '../format'
import { Term } from './Glossary'
import { useGlossary } from './glossaryContext'
import { Button, Icon, IconButton, Loader } from './ui'

const POSITION = { haut: 'Haut de page', milieu: 'Milieu de page', bas: 'Bas de page' }

function parseNumber(text: string): number | null {
  const clean = text.replace(/[\s  €]/g, '').replace(',', '.')
  if (clean === '') return null
  return /^-?\d+(\.\d+)?$/.test(clean) ? Number(clean) : NaN
}

type State = { status: 'loading' } | { status: 'error'; message: string } | { status: 'done'; result: LocateResult }

export function MissingHelp({ exercise, ratio, onGoParams, onChanged, notify }: {
  exercise: Exercise; ratio: RatioValue; onGoParams: () => void
  onChanged: (company: Company) => void; notify: (message: string, level?: 'error') => void
}) {
  const { glossary } = useGlossary()
  const key = ratio.missing_key!
  const unit = glossary?.terms[key]?.unit ?? 'eur'
  const isCount = unit === 'count'
  const [attempt, setAttempt] = useState(0)
  // résultat de la dernière recherche, rattaché à sa demande : une nouvelle demande affiche « en cours » d'elle-même
  const request = `${exercise.id}|${key}|${attempt}`
  const [answer, setAnswer] = useState<{ request: string; state: State } | null>(null)
  const state: State = answer?.request === request ? answer.state : { status: 'loading' }
  const [value, setValue] = useState('')
  const [motif, setMotif] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    let cancelled = false
    api.locate(exercise.id, key)
      .then((result) => { if (!cancelled) setAnswer({ request, state: { status: 'done', result } }) })
      .catch((err) => {
        if (!cancelled) setAnswer({ request, state: { status: 'error', message: err instanceof ApiError ? err.message : 'Recherche impossible.' } })
      })
    return () => { cancelled = true }
  }, [exercise.id, key, request])

  const save = async (e: FormEvent) => {
    e.preventDefault()
    const n = parseNumber(value)
    if (n === null) { setError('Saisir une valeur.'); return }
    if (Number.isNaN(n)) { setError(isCount ? 'Saisir un nombre, par exemple 7.' : 'Saisir un montant en euros, par exemple 12 500.'); return }
    if (isCount && n <= 0) { setError('L’effectif doit être strictement positif.'); return }
    setError(null)
    setSaving(true)
    try {
      onChanged(await api.setOverride(exercise.id, key, n, motif.trim()))
      notify(`« ${ratio.missing_label} » enregistré, ratios recalculés.`)
    } catch (err) {
      notify(err instanceof ApiError ? err.message : 'Enregistrement impossible.', 'error')
    } finally {
      setSaving(false)
    }
  }

  const result = state.status === 'done' ? state.result : null

  return (
    <section className="sheet-section missing-help">
      <h3>Où trouver « <Term k={key}>{ratio.missing_label}</Term> » ?</h3>

      {state.status === 'loading' && <Loader small label="Recherche dans le PDF…" />}
      {state.status === 'error' && (
        <div className="banner banner-error" role="alert">
          <Icon name="error" />
          <div className="banner-text">{state.message}</div>
          <Button icon="refresh" onClick={() => setAttempt(attempt + 1)}>Réessayer</Button>
        </div>
      )}

      {result && (
        <>
          {result.hors_bilan && <p className="missing-note"><Icon name="info" size={20} />{result.hors_bilan}</p>}
          {result.composition.length > 0 && (
            <p className="missing-note"><Icon name="functions" size={20} />Cette donnée additionne {result.composition.length} lignes du bilan : {result.composition.join(' ; ')}.</p>
          )}
          {result.n1 && result.candidats.length > 0 && (
            <p className="missing-note"><Icon name="info" size={20} />Il s’agit de la valeur de l’exercice précédent : sur ces lignes, lisez la colonne N-1.</p>
          )}
          {result.candidats.length === 0 ? (
            <p className="missing-note"><Icon name="search_off" size={20} />Aucun passage ressemblant dans « {result.fichier} ».</p>
          ) : (
            <>
              <p className="muted">Passages de « {result.fichier} » dont l’intitulé ressemble le plus, du plus au moins proche :</p>
              <ul className="list list-compact">
                {result.candidats.map((c, i) => (
                  <li key={i} className="list-item candidate">
                    <span className="page-badge"><small>page</small>{c.page}</span>
                    <span className="list-text">
                      <span className="list-headline">« {c.texte} »</span>
                      <span className="list-supporting">{POSITION[c.position]} · ressemblance {percent(c.score).replace(',0', '')}</span>
                      {c.montants.length > 0 && (
                        <span className="amounts">
                          {c.montants.map((m, j) => ratio.saisie === 'donnee'
                            ? <button key={j} type="button" className="chip" title="Reprendre cette valeur" onClick={() => { setValue(String(m)); setError(null) }}>{isCount ? m : euros(m)}</button>
                            : <span key={j} className="chip chip-static">{euros(m)}</span>)}
                        </span>
                      )}
                    </span>
                    <a className="icon-btn icon-btn-tonal" href={api.pdfUrl(exercise.id, c.page)} target="_blank" rel="noreferrer"
                      aria-label={`Ouvrir le PDF à la page ${c.page}`} title={`Ouvrir le PDF à la page ${c.page}`}>
                      <Icon name="open_in_new" />
                    </a>
                  </li>
                ))}
              </ul>
            </>
          )}
        </>
      )}

      {ratio.saisie === 'donnee' && (
        <form className="missing-form" onSubmit={save} noValidate>
          <div className={`field ${error ? 'invalid' : ''}`}>
            <label className="text-field">
              <span className="text-field-label">{ratio.missing_label} · {exercise.exercice}</span>
              <span className="text-field-input">
                <input inputMode="decimal" value={value} aria-invalid={!!error} placeholder={isCount ? '7' : '12 500'}
                  onChange={(e) => { setValue(e.target.value); setError(null) }} />
                {!isCount && <span className="text-field-suffix">€</span>}
              </span>
            </label>
            {error
              ? <span className="field-supporting field-error"><Icon name="error" size={16} fill />{error}</span>
              : <span className="field-supporting">Touchez un montant ci-dessus pour le reprendre, ou saisissez la valeur lue dans le document.</span>}
            <label className="text-field">
              <span className="text-field-label">Source ou motif (facultatif)</span>
              <span className="text-field-input">
                <input value={motif} maxLength={300} placeholder="ex. plaquette p. 12, mail du cédant"
                  onChange={(e) => setMotif(e.target.value)} />
              </span>
            </label>
          </div>
          <Button variant="filled" type="submit" icon="check" disabled={saving}>{saving ? 'Enregistrement…' : 'Enregistrer'}</Button>
        </form>
      )}
      {ratio.saisie === 'parametre' && <Button variant="filled" icon="edit" onClick={onGoParams}>Saisir dans Hypothèses</Button>}
    </section>
  )
}

/** Valeurs saisies à la main pour l'exercice affiché, avec retrait possible. */
export function OverridesCard({ exercise, onChanged, notify }: {
  exercise: Exercise; onChanged: (company: Company) => void; notify: (message: string, level?: 'error') => void
}) {
  const { glossary } = useGlossary()
  const entries = Object.entries(exercise.overrides)
  if (entries.length === 0) return null

  const remove = async (key: string) => {
    try {
      onChanged(await api.setOverride(exercise.id, key, null))
      notify('Valeur retirée, ratios recalculés.')
    } catch (err) {
      notify(err instanceof ApiError ? err.message : 'Retrait impossible.', 'error')
    }
  }

  return (
    <section className="card params">
      <h2 className="card-title">Valeurs saisies à la main · exercice {exercise.exercice}</h2>
      <ul className="list list-compact">
        {entries.map(([key, value]) => (
          <li key={key} className="list-item">
            <span className="list-text"><span className="list-headline"><Term k={key} /></span></span>
            <span className="list-value">{formatTerm(value, glossary?.terms[key]?.unit ?? 'eur')}</span>
            <IconButton icon="delete" label="Retirer cette valeur" onClick={() => void remove(key)} />
          </li>
        ))}
      </ul>
    </section>
  )
}
