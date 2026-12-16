import { useRef, useState, type DragEvent, type ReactNode } from 'react'
import { Button, Icon, Loader, Modal } from './ui'

export interface UploadItem {
  key: number
  file: File
  state: 'pending' | 'ok' | 'error' | 'doublon'
  code?: string
  message?: string
  companyId?: number
  entreprise?: string
  exercice?: number
  replaced?: boolean
}

function pdfFiles(list: FileList | null): File[] {
  return list ? Array.from(list) : []
}

/** Zone de dépôt : glisser-déposer ou clic. `children` reçoit l'état de survol. */
export function DropZone({ onFiles, disabled, className = '', children }: {
  onFiles: (files: File[]) => void; disabled?: boolean; className?: string; children: (over: boolean, browse: () => void) => ReactNode
}) {
  const [input, setInput] = useState<HTMLInputElement | null>(null)   // le sélecteur de fichiers caché
  const depth = useRef(0)
  const [over, setOver] = useState(false)
  const hasFiles = (e: DragEvent) => Array.from(e.dataTransfer.types).includes('Files')
  const openPicker = () => { if (!disabled) input?.click() }

  return (
    <div
      className={`${className} ${over ? 'drag-over' : ''}`}
      onDragEnter={(e) => { if (!hasFiles(e) || disabled) return; e.preventDefault(); depth.current += 1; setOver(true) }}
      onDragOver={(e) => { if (hasFiles(e) && !disabled) e.preventDefault() }}
      onDragLeave={() => { depth.current = Math.max(0, depth.current - 1); if (depth.current === 0) setOver(false) }}
      onDrop={(e) => {
        if (!hasFiles(e) || disabled) return
        e.preventDefault(); depth.current = 0; setOver(false)
        onFiles(pdfFiles(e.dataTransfer.files))
      }}
    >
      <input ref={setInput} type="file" accept="application/pdf,.pdf" multiple hidden
        onChange={(e) => { onFiles(pdfFiles(e.target.files)); e.target.value = '' }} />
      {children(over, openPicker)}
    </div>
  )
}

const STATE_ICON = { ok: 'check_circle', error: 'error', doublon: 'content_copy' } as const

export function UploadDialog({ items, busy, onClose, onReplace, onReroute }: {
  items: UploadItem[]; busy: boolean; onClose: () => void
  onReplace: (item: UploadItem) => void; onReroute: (item: UploadItem) => void
}) {
  const ok = items.filter((i) => i.state === 'ok').length
  const title = busy ? 'Analyse des bilans…' : `${ok} bilan${ok > 1 ? 's' : ''} importé${ok > 1 ? 's' : ''} sur ${items.length}`
  return (
    <Modal kind="dialog" title={title} onClose={busy ? () => {} : onClose}
      footer={<Button variant="filled" disabled={busy} onClick={onClose}>{ok > 0 ? 'Voir le tableau de bord' : 'Fermer'}</Button>}>
      {busy && <div className="wavy" role="progressbar" aria-label="Analyse en cours" />}
      <ul className="upload-list">
        {items.map((item) => (
          <li key={item.key} className={`upload-item upload-${item.state}`}>
            <span className="upload-state">
              {item.state === 'pending' ? <Loader small /> : <Icon name={STATE_ICON[item.state]} fill />}
            </span>
            <div className="upload-text">
              <strong>{item.file.name}</strong>
              <span>
                {item.state === 'pending' && 'Lecture de la liasse fiscale…'}
                {item.state === 'ok' && `${item.entreprise} · exercice ${item.exercice}${item.replaced ? ' (remplacé)' : ''}`}
                {(item.state === 'error' || item.state === 'doublon') && item.message}
              </span>
            </div>
            {item.state === 'doublon' && <Button variant="tonal" disabled={busy} onClick={() => onReplace(item)}>Remplacer</Button>}
            {item.state === 'error' && item.code === 'siret_different' && (
              <Button variant="tonal" disabled={busy} onClick={() => onReroute(item)}>Importer dans son entreprise</Button>
            )}
          </li>
        ))}
      </ul>
    </Modal>
  )
}

export function NewCompany({ onFiles, disabled }: { onFiles: (files: File[]) => void; disabled: boolean }) {
  return (
    <div className="new-company">
      <h1 className="display">Nouvelle entreprise</h1>
      <p className="lead">Déposez ses bilans : VALEXIA lit la liasse fiscale, rattache les exercices entre eux et calcule 66 ratios financiers.</p>
      <DropZone onFiles={onFiles} disabled={disabled} className="dropzone">
        {(over, browse) => (
          <button type="button" className="dropzone-inner" onClick={browse} disabled={disabled}>
            <span className="drop-shape" aria-hidden="true"><Icon name="upload_file" size={40} /></span>
            <span className="drop-title">{over ? 'Relâchez pour analyser' : 'Glissez les PDF ici'}</span>
            <span className="drop-sub">ou cliquez pour les choisir · un PDF par exercice, plusieurs à la fois</span>
          </button>
        )}
      </DropZone>
      <ul className="hints">
        <li><Icon name="description" size={20} />Liasse fiscale au régime réel normal (formulaires DGFiP 2050 à 2053)</li>
        <li><Icon name="link" size={20} />L’entreprise est reconnue par son SIRET, l’exercice N-1 est relié automatiquement</li>
        <li><Icon name="lock" size={20} />Tout reste sur cette machine : aucun envoi en ligne</li>
      </ul>
    </div>
  )
}
