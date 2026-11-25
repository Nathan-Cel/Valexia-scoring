// EBE retraité : de l'EBE comptable à l'EBE représentatif de la performance récurrente.
// L'utilisateur saisit chaque retraitement (montant, source, justification) et le valide ; seuls les retraitements
// validés entrent dans l'EBE retraité. Les chiffres de la liasse ne sont jamais modifiés.
import { useState, type FormEvent } from 'react'
import { api, ApiError, type Company, type Exercise, type Retraitement, type RetraitementStatut } from '../api'
import { euros, eurosCompact, formatRatio } from '../format'
import { Banner, Button, Icon, IconButton } from './ui'

const STATUT: Record<RetraitementStatut, { label: string; icon: string }> = {
  propose: { label: 'À valider', icon: 'pending' },
  valide: { label: 'Validé', icon: 'check_circle' },
  rejete: { label: 'Rejeté', icon: 'cancel' },
}
const signed = (n: number) => `${n > 0 ? '+' : n < 0 ? '−' : ''}${euros(Math.abs(n))}`

function parseAmount(text: string): number | null {
  const clean = text.replace(/[\s  €]/g, '').replace('−', '-').replace(',', '.')
  if (clean === '' || !/^[+-]?\d+(\.\d+)?$/.test(clean)) return null
  return Number(clean)
}

export function Retraitements({ company, exercise, onChanged, notify }: {
  company: Company; exercise: Exercise; onChanged: (c: Company) => void; notify: (m: string, level?: 'error') => void
}) {
  const ebe = exercise.ebe
  const normatif = company.ebe_normatif
  const cats = company.categories_retraitement
  const [categorie, setCategorie] = useState(Object.keys(cats)[0])
  const [libelle, setLibelle] = useState('')
  const [montant, setMontant] = useState('')
  const [source, setSource] = useState('')
  const [justification, setJustification] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const run = async (fn: () => Promise<Company>, done: string) => {
    setBusy(true)
    try {
      onChanged(await fn())
      notify(done)
    } catch (err) {
      notify(err instanceof ApiError ? err.message : 'Opération impossible.', 'error')
    } finally {
      setBusy(false)
    }
  }

  const add = async (e: FormEvent) => {
    e.preventDefault()
    const n = parseAmount(montant)
    if (!libelle.trim()) { setError('Indiquez un libellé.'); return }
    if (n === null || n === 0) { setError('Saisissez un montant non nul, par exemple 12 000 ou −35 000.'); return }
    setError(null)
    await run(() => api.addRetraitement(exercise.id, { categorie, libelle, montant: n, source, justification }),
      'Retraitement ajouté : validez-le pour qu’il compte dans l’EBE retraité.')
    setLibelle(''); setMontant(''); setSource(''); setJustification('')
  }

  const setStatut = (r: Retraitement, statut: RetraitementStatut) =>
    run(() => api.patchRetraitement(r.id, { statut }), statut === 'valide' ? 'Retraitement validé, EBE retraité recalculé.' : 'Statut mis à jour.')

  return (
    <div className="retraitements">
      <Banner level="info">
        Chaque retraitement est saisi et justifié par l’analyste, puis validé : seuls les retraitements validés comptent.
        Un montant positif augmente l’EBE (charge réintégrée), un montant négatif le diminue (charge manquante).
        Les chiffres de la liasse ne sont jamais modifiés.
      </Banner>

      <section className="card retr-card">
        <h2 className="card-title">EBE comptable et retraité par exercice</h2>
        <div className="table-wrap">
          <table className="data retr-years">
            <thead><tr><th>Exercice</th><th className="num">EBE comptable</th><th className="num">Retraitements validés</th><th className="num">EBE retraité</th><th className="num">Taux d’EBE retraité</th><th className="num">À valider</th></tr></thead>
            <tbody>
              {company.exercises.map((e) => (
                <tr key={e.id} className={e.id === exercise.id ? 'current' : ''}>
                  <th scope="row">{e.exercice}</th>
                  <td className="num">{eurosCompact(e.ebe.ebe_comptable)}</td>
                  <td className="num">{e.ebe.total_retraitements ? signed(e.ebe.total_retraitements) : '—'}</td>
                  <td className="num"><strong>{eurosCompact(e.ebe.ebe_retraite)}</strong></td>
                  <td className="num">{formatRatio(e.ebe.multiples.taux_ebe_retraite, 'pct')}</td>
                  <td className="num">{e.ebe.en_attente || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {normatif && (
          <div className="retr-normatif">
            <div>
              <span className="exec-kicker">EBE normatif de référence</span>
              <strong className="exec-big">{euros(normatif.moyenne_ponderee)}</strong>
              <span className="exec-sub">
                Moyenne pondérée des EBE retraités {normatif.exercices.slice().reverse().map((y, i) => `${y} (${Math.round(normatif.ponderation[i] * 100)} %)`).join(', ')}
                {' · '}moyenne simple {euros(normatif.moyenne_simple)} · dernier exercice {euros(normatif.dernier)}
              </span>
            </div>
            {normatif.alerte && <p className="retr-alert"><Icon name="warning" size={18} fill />{normatif.alerte}</p>}
          </div>
        )}
      </section>

      <section className="card retr-card">
        <h2 className="card-title">Tableau de passage · exercice {exercise.exercice}</h2>
        <table className="data retr-passage">
          <tbody>
            <tr className="total"><th scope="row">EBE comptable (liasse)</th><td className="num">{euros(ebe.ebe_comptable)}</td></tr>
            {ebe.lignes.map((l) => (
              <tr key={l.id}><th scope="row">{cats[l.categorie] ?? l.categorie}<span className="retr-sub">{l.libelle}</span></th><td className="num">{signed(l.montant)}</td></tr>
            ))}
            {ebe.lignes.length === 0 && <tr><td colSpan={2} className="muted">Aucun retraitement validé pour cet exercice.</td></tr>}
            <tr className="total"><th scope="row">EBE retraité</th><td className="num">{euros(ebe.ebe_retraite)}</td></tr>
          </tbody>
        </table>
        {ebe.en_attente > 0 && <p className="muted">{ebe.en_attente} retraitement(s) à valider, pour {signed(ebe.en_attente_montant)} : non comptés.</p>}
        <dl className="facts retr-multiples">
          <dt>Taux d’EBE retraité</dt><dd>{formatRatio(ebe.multiples.taux_ebe_retraite, 'pct')}</dd>
          <dt>Prix / EBE retraité</dt><dd>{ebe.multiples.prix_sur_ebe_retraite == null ? 'prix non saisi ou EBE ≤ 0' : formatRatio(ebe.multiples.prix_sur_ebe_retraite, 'x')}</dd>
          <dt>VE / EBE retraité</dt><dd>{ebe.multiples.ve_sur_ebe_retraite == null ? 'prix non saisi ou EBE ≤ 0' : formatRatio(ebe.multiples.ve_sur_ebe_retraite, 'x')}</dd>
        </dl>
      </section>

      <section className="card retr-card">
        <h2 className="card-title">Retraitements · exercice {exercise.exercice}</h2>
        {ebe.retraitements.length === 0 ? <p className="muted">Aucun retraitement saisi.</p> : (
          <ul className="retr-list">
            {ebe.retraitements.map((r) => (
              <li key={r.id} className={`retr-item retr-${r.statut}`}>
                <div className="retr-main">
                  <span className="retr-cat">{cats[r.categorie] ?? r.categorie}</span>
                  <strong>{r.libelle}</strong>
                  {(r.source || r.justification) && (
                    <span className="retr-sub">{r.source && <>Source : {r.source}</>}{r.source && r.justification && ' · '}{r.justification}</span>
                  )}
                </div>
                <span className="retr-amount">{signed(r.montant)}</span>
                <span className={`retr-status retr-status-${r.statut}`}><Icon name={STATUT[r.statut].icon} size={16} fill />{STATUT[r.statut].label}</span>
                <div className="retr-actions">
                  {r.statut !== 'valide' && <Button variant="tonal" icon="check" disabled={busy} onClick={() => void setStatut(r, 'valide')}>Valider</Button>}
                  {r.statut !== 'rejete' && <Button icon="close" disabled={busy} onClick={() => void setStatut(r, 'rejete')}>Rejeter</Button>}
                  <IconButton icon="delete" label="Supprimer ce retraitement" disabled={busy}
                    onClick={() => void run(() => api.deleteRetraitement(r.id), 'Retraitement supprimé.')} />
                </div>
              </li>
            ))}
          </ul>
        )}

        <form className="retr-form" onSubmit={add} noValidate>
          <h3>Ajouter un retraitement</h3>
          <label className="text-field">
            <span className="text-field-label">Catégorie</span>
            <select value={categorie} onChange={(e) => setCategorie(e.target.value)}>
              {Object.entries(cats).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </label>
          <label className="text-field">
            <span className="text-field-label">Libellé</span>
            <span className="text-field-input"><input value={libelle} maxLength={200} placeholder="ex. Salaire du dirigeant au prix du marché" onChange={(e) => setLibelle(e.target.value)} /></span>
          </label>
          <label className="text-field">
            <span className="text-field-label">Montant (+ augmente l’EBE, − le diminue)</span>
            <span className="text-field-input"><input inputMode="decimal" value={montant} placeholder="−35 000" onChange={(e) => setMontant(e.target.value)} /><span className="text-field-suffix">€</span></span>
          </label>
          <label className="text-field">
            <span className="text-field-label">Source</span>
            <span className="text-field-input"><input value={source} maxLength={200} placeholder="ex. grand livre 641, bail commercial" onChange={(e) => setSource(e.target.value)} /></span>
          </label>
          <label className="text-field retr-wide">
            <span className="text-field-label">Justification</span>
            <span className="text-field-input"><input value={justification} maxLength={500} placeholder="ex. Le dirigeant se verse 20 k€ ; un directeur coûterait 55 k€ chargés" onChange={(e) => setJustification(e.target.value)} /></span>
          </label>
          {error && <span className="field-supporting field-error"><Icon name="error" size={16} fill />{error}</span>}
          <div className="form-actions"><Button variant="filled" type="submit" icon="add" disabled={busy}>Ajouter (à valider)</Button></div>
        </form>
      </section>
    </div>
  )
}
