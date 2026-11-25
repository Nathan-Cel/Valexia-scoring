// « Voir dans le PDF » : la page où une donnée a été lue, avec son montant, son code et son intitulé surlignés.
import { useEffect, useRef, useState } from 'react'
import { api, ApiError, type HighlightResult, type PdfTarget } from '../api'
import { euros } from '../format'
import { Banner, Icon, Loader, Modal } from './ui'

const KIND_LABEL = { value: 'Montant lu', label: 'Intitulé', code: 'Code de la ligne' }

export function PdfFind({ target, onClose }: { target: PdfTarget; onClose: () => void }) {
  const [result, setResult] = useState<HighlightResult | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loaded, setLoaded] = useState(false)
  const first = useRef<HTMLSpanElement>(null)

  useEffect(() => {
    let cancelled = false
    api.highlight(target)
      .then((r) => { if (!cancelled) setResult(r) })
      .catch((err) => { if (!cancelled) setError(err instanceof ApiError ? err.message : 'Impossible de retrouver cette donnée dans le PDF.') })
    return () => { cancelled = true }
  }, [target])

  // une fois l'image chargée, amener le montant surligné au milieu de l'écran
  useEffect(() => {
    if (loaded) first.current?.scrollIntoView({ block: 'center', behavior: 'smooth' })
  }, [loaded])

  const pct = (v: number, total: number) => `${(v / total) * 100}%`
  const firstValue = result?.boxes.findIndex((b) => b.kind === 'value') ?? -1

  return (
    <Modal kind="sheet" className="pdf-sheet" onClose={onClose}
      headline={<span className="sheet-kicker">Voir dans le PDF{result && <> · {result.form ? `formulaire ${result.form} · ` : ''}page {result.page}</>}</span>}
      title={target.title}>
      {error && <Banner level="error">{error}</Banner>}
      {!result && !error && <Loader label="Recherche de la donnée dans le PDF…" />}
      {result && (
        <div className="pdf-find">
          <ul className="pdf-codes">
            {result.codes.map((c) => (
              <li key={c.code}>
                <code>{c.code}</code>
                <span className="pdf-codes-label">{c.label}</span>
                <strong>{c.value == null ? 'non lu' : euros(c.value)}</strong>
              </li>
            ))}
          </ul>
          <div className="pdf-legend" aria-hidden="true">
            {(['value', 'label', 'code'] as const).map((k) => <span key={k}><i className={`pdf-swatch pdf-${k}`} />{KIND_LABEL[k]}</span>)}
          </div>
          {result.boxes.length === 0 && (
            <Banner level="warning">La ligne n’a pas été repérée sur la page : la page est affichée sans surlignage.</Banner>
          )}
          <div className="pdf-page" style={{ aspectRatio: `${result.width} / ${result.height}` }}>
            <img src={api.pageImageUrl(target.exerciseId, result.page)} alt={`Page ${result.page} de ${result.fichier}`}
              onLoad={() => setLoaded(true)} />
            {loaded && result.boxes.map((b, i) => (
              <span key={i} ref={i === firstValue ? first : undefined} className={`pdf-box pdf-${b.kind}`}
                title={`${KIND_LABEL[b.kind]} · ${b.code}`}
                style={{
                  left: pct(b.x0 - 2, result.width), top: pct(b.y0 - 2, result.height),
                  width: pct(b.x1 - b.x0 + 4, result.width), height: pct(b.y1 - b.y0 + 4, result.height),
                }} />
            ))}
            {!loaded && <div className="pdf-page-loading"><Loader small label={`Page ${result.page}…`} /></div>}
          </div>
          <a className="btn btn-outlined pdf-open" href={api.pdfUrl(target.exerciseId, result.page)} target="_blank" rel="noreferrer">
            <Icon name="open_in_new" size={20} />Ouvrir le PDF complet à la page {result.page}
          </a>
        </div>
      )}
    </Modal>
  )
}

/** Bouton « Voir dans le PDF » : explicite, avec la page, pour ne pas être confondu avec un simple lien. */
export function FindInPdfButton({ page, onClick, compact = false }: { page: number; onClick: () => void; compact?: boolean }) {
  return (
    <button type="button" className={`find-btn ${compact ? 'find-btn-compact' : ''}`} onClick={(e) => { e.stopPropagation(); onClick() }}
      title={`Voir la donnée surlignée dans le PDF, page ${page}`}>
      <Icon name="find_in_page" size={18} />
      {compact ? <>p. {page}</> : <>Voir dans le PDF · p. {page}</>}
    </button>
  )
}
