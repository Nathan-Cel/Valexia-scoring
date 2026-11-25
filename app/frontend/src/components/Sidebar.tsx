import { useMemo, useState } from 'react'
import type { CompanySummary } from '../api'
import { siretFr } from '../format'
import { Icon, IconButton, Loader } from './ui'

interface Props {
  companies: CompanySummary[] | null
  selected: number | null
  onSelect: (id: number | null) => void
  theme: 'light' | 'dark'
  onToggleTheme: () => void
  online: boolean
}

export function Sidebar({ companies, selected, onSelect, theme, onToggleTheme, online }: Props) {
  const [query, setQuery] = useState('')
  const shown = useMemo(() => {
    const q = query.trim().toLowerCase()
    return (companies ?? []).filter((c) => !q || c.name.toLowerCase().includes(q) || c.siret.includes(q.replace(/\s/g, '')))
  }, [companies, query])

  return (
    <nav className="sidebar" aria-label="Entreprises">
      <div className="brand">
        <span className="brand-mark" aria-hidden="true"><Icon name="query_stats" fill /></span>
        <span className="brand-name">VALEXIA</span>
      </div>

      <button type="button" className={`fab ${selected === null ? 'fab-on' : ''}`} onClick={() => onSelect(null)}>
        <Icon name="add" />
        Nouvelle entreprise
      </button>

      <label className="search-bar">
        <Icon name="search" />
        <input type="search" placeholder="Nom ou SIRET" value={query} onChange={(e) => setQuery(e.target.value)} />
      </label>

      <div className="company-list">
        {companies === null && online && <Loader small label="Chargement…" />}
        {companies !== null && companies.length === 0 && (
          <p className="list-empty">Aucune entreprise pour l’instant. Déposez un bilan pour commencer.</p>
        )}
        {companies !== null && companies.length > 0 && shown.length === 0 && (
          <p className="list-empty">Aucun résultat pour « {query} ».</p>
        )}
        {shown.map((c, i) => (
          <button key={c.id} type="button" className={`company ${c.id === selected ? 'on' : ''}`}
            aria-current={c.id === selected ? 'page' : undefined} onClick={() => onSelect(c.id)}>
            <span className={`avatar shape-${i % 4}`} aria-hidden="true">{c.name.trim()[0]?.toUpperCase() ?? '?'}</span>
            <span className="company-text">
              <span className="company-name">{c.name}</span>
              <span className="company-meta">
                {siretFr(c.siret)}
                {c.exercices.length > 0 && ` · ${c.exercices.length === 1 ? c.exercices[0] : `${c.exercices[0]}–${c.exercices[c.exercices.length - 1]}`}`}
              </span>
            </span>
          </button>
        ))}
      </div>

      <div className="sidebar-foot">
        <span className={`server ${online ? 'server-on' : 'server-off'}`}>
          <span className="server-dot" />
          {online ? 'Local · connecté' : 'Serveur injoignable'}
        </span>
        <IconButton icon={theme === 'dark' ? 'light_mode' : 'dark_mode'} label={theme === 'dark' ? 'Thème clair' : 'Thème sombre'} onClick={onToggleTheme} />
      </div>
    </nav>
  )
}
