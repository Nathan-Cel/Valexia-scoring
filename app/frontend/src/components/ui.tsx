// Composants Material 3 Expressive : icônes Material Symbols, boutons, groupe de boutons connectés, onglets,
// indicateur de chargement à forme changeante, snackbar, dialogue et feuille latérale.
import { useEffect, useRef, type ButtonHTMLAttributes, type ReactNode } from 'react'
import type { Rating } from '../api'

/** Icône Material Symbols Rounded ; `fill` active la version pleine (état sélectionné). */
export function Icon({ name, size = 24, fill = false }: { name: string; size?: number; fill?: boolean }) {
  return (
    <span className="icon" aria-hidden="true" style={{ fontSize: size, fontVariationSettings: `'FILL' ${fill ? 1 : 0}, 'opsz' ${Math.min(48, Math.max(20, size))}` }}>
      {name}
    </span>
  )
}

type ButtonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: 'filled' | 'tonal' | 'outlined' | 'text' | 'error'
  icon?: string
  children?: ReactNode
}

export function Button({ variant = 'text', icon, children, className = '', ...rest }: ButtonProps) {
  return (
    <button type="button" className={`btn btn-${variant} ${className}`} {...rest}>
      {icon && <Icon name={icon} size={20} />}
      {children}
    </button>
  )
}

export function IconButton({ icon, label, variant = 'standard', className = '', ...rest }: ButtonHTMLAttributes<HTMLButtonElement> & {
  icon: string; label: string; variant?: 'standard' | 'tonal' | 'filled'
}) {
  return (
    <button type="button" className={`icon-btn icon-btn-${variant} ${className}`} aria-label={label} title={label} {...rest}>
      <Icon name={icon} />
    </button>
  )
}

/** Indicateur de chargement M3 Expressive : une forme qui se transforme en tournant. */
export function Loader({ label, small = false }: { label?: string; small?: boolean }) {
  return (
    <div className={`loader ${small ? 'loader-small' : ''}`} role="status" aria-label={label ?? 'Chargement'}>
      <span className="loader-container"><span className="loader-shape" /></span>
      {label && <span className="loader-label">{label}</span>}
    </div>
  )
}

const NOTE_ICON = { error: 'error', warning: 'warning', info: 'info' } as const

export function Banner({ level, children, action }: { level: 'error' | 'warning' | 'info'; children: ReactNode; action?: ReactNode }) {
  return (
    <div className={`banner banner-${level}`} role={level === 'error' ? 'alert' : 'status'}>
      <Icon name={NOTE_ICON[level]} />
      <div className="banner-text">{children}</div>
      {action}
    </div>
  )
}

export interface Snack {
  id: number
  message: string
  level?: 'error'
  actionLabel?: string
  onAction?: () => void
}

export function Snackbar({ snack, onClose }: { snack: Snack | null; onClose: () => void }) {
  useEffect(() => {
    if (!snack) return
    const timer = setTimeout(onClose, snack.actionLabel ? 8000 : 5000)
    return () => clearTimeout(timer)
  }, [snack, onClose])
  if (!snack) return null
  return (
    <div className={`snackbar ${snack.level === 'error' ? 'snackbar-error' : ''}`} role="status" key={snack.id}>
      <span className="snackbar-text">{snack.message}</span>
      {snack.actionLabel && (
        <button type="button" className="snackbar-action" onClick={() => { snack.onAction?.(); onClose() }}>{snack.actionLabel}</button>
      )}
      <button type="button" className="snackbar-close" aria-label="Fermer" onClick={onClose}><Icon name="close" size={20} /></button>
    </div>
  )
}

/** Dialogue (centré) ou feuille latérale modale : fermeture par Échap et clic sur le voile. */
export function Modal({ kind, title, onClose, children, footer, headline, className = '' }: {
  kind: 'dialog' | 'sheet'; title: ReactNode; onClose: () => void; children: ReactNode; footer?: ReactNode; headline?: ReactNode
  className?: string
}) {
  const scrim = useRef<HTMLDivElement>(null)
  useEffect(() => {
    // fenêtres superposées (le PDF ouvert depuis le rapport) : Échap ne ferme que celle du dessus
    const onKey = (e: KeyboardEvent) => {
      const all = document.querySelectorAll('.scrim')
      if (e.key === 'Escape' && all[all.length - 1] === scrim.current) onClose()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])
  return (
    <div ref={scrim} className="scrim" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className={`${kind} ${className}`} role="dialog" aria-modal="true">
        <header className="modal-head">
          <div className="modal-title">
            {headline}
            <h2>{title}</h2>
          </div>
          <IconButton icon="close" label="Fermer" onClick={onClose} />
        </header>
        <div className="modal-body">{children}</div>
        {footer && <footer className="modal-foot">{footer}</footer>}
      </div>
    </div>
  )
}

/** Groupe de boutons connectés (M3 Expressive) : l'option choisie s'arrondit complètement. */
export function ButtonGroup<T extends string | number>({ options, value, onChange, label }: {
  options: { value: T; label: ReactNode }[]; value: T; onChange: (v: T) => void; label: string
}) {
  return (
    <div className="button-group" role="group" aria-label={label}>
      {options.map((o) => (
        <button key={String(o.value)} type="button" className={o.value === value ? 'on' : ''}
          aria-pressed={o.value === value} onClick={() => onChange(o.value)}>
          {o.value === value && <Icon name="check" size={18} />}
          {o.label}
        </button>
      ))}
    </div>
  )
}

/** Onglets principaux M3. */
export function Tabs<T extends string>({ tabs, value, onChange }: {
  tabs: { value: T; label: string; badge?: ReactNode }[]; value: T; onChange: (v: T) => void
}) {
  return (
    <div className="tabs" role="tablist">
      {tabs.map((t) => (
        <button key={t.value} type="button" role="tab" aria-selected={t.value === value} className={t.value === value ? 'on' : ''} onClick={() => onChange(t.value)}>
          <span className="tab-label">{t.label}{t.badge}</span>
        </button>
      ))}
    </div>
  )
}

/** Puce de filtre M3 : coche en tête quand elle est sélectionnée. */
export function FilterChip({ selected, onClick, children }: { selected: boolean; onClick: () => void; children: ReactNode }) {
  return (
    <button type="button" className={`chip ${selected ? 'on' : ''}`} aria-pressed={selected} onClick={onClick}>
      {selected && <Icon name="check" size={18} />}
      {children}
    </button>
  )
}

export const RATING = {
  good: { label: 'Bon', icon: 'check_circle' },
  medium: { label: 'À surveiller', icon: 'error' },
  bad: { label: 'Faible', icon: 'cancel' },
} as const

/** Appréciation d'un ratio : toujours une icône et un mot, jamais la couleur seule. */
export function RatingChip({ rating, compact = false }: { rating: Rating; compact?: boolean }) {
  const r = RATING[rating]
  return (
    <span className={`rating rating-${rating} ${compact ? 'rating-compact' : ''}`}>
      <Icon name={r.icon} size={compact ? 16 : 18} fill />
      {r.label}
    </span>
  )
}
