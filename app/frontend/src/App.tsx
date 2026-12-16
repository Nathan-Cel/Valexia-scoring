import { useCallback, useEffect, useRef, useState } from 'react'
import { api, ApiError, MAX_PDF_BYTES, type Company, type CompanySummary, type Exercise, type Glossary, type UploadResult } from './api'
import { Dashboard } from './components/Dashboard'
import { Sidebar } from './components/Sidebar'
import { NewCompany, UploadDialog, type UploadItem } from './components/Upload'
import { Banner, Button, IconButton, Loader, Snackbar, type Snack } from './components/ui'

type Theme = 'light' | 'dark'

function readHash(): number | null {
  const match = window.location.hash.match(/^#\/entreprise\/(\d+)$/)
  return match ? Number(match[1]) : null
}

function initialTheme(): Theme {
  try {
    const saved = localStorage.getItem('valexia-theme')
    if (saved === 'light' || saved === 'dark') return saved
  } catch { /* stockage indisponible */ }
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

let nextKey = 1

export default function App() {
  const [companies, setCompanies] = useState<CompanySummary[] | null>(null)
  const [selected, setSelected] = useState<number | null>(readHash)
  // dernière entreprise chargée (ou son erreur), rattachée à son id : rien à remettre à zéro quand la sélection change
  const [loaded, setLoaded] = useState<{ id: number; company: Company | null; error: string | null } | null>(null)
  const current = loaded !== null && loaded.id === selected ? loaded : null
  const company = current?.company ?? null
  const loadError = current?.error ?? null
  const [glossary, setGlossary] = useState<Glossary | null>(null)
  const [online, setOnline] = useState(true)
  const [pdftotext, setPdftotext] = useState(true)
  const [snack, setSnack] = useState<Snack | null>(null)
  const [upload, setUpload] = useState<{ items: UploadItem[]; busy: boolean } | null>(null)
  const [theme, setTheme] = useState<Theme>(initialTheme)
  const [navOpen, setNavOpen] = useState(false)
  const requested = useRef(0)

  const notify = useCallback((message: string, level?: 'error', actionLabel?: string, onAction?: () => void) => {
    setSnack({ id: Date.now(), message, level, actionLabel, onAction })
  }, [])
  const closeSnack = useCallback(() => setSnack(null), [])

  /** Toute erreur réseau bascule l'interface en mode « serveur injoignable ». */
  const report = useCallback((err: unknown, fallback: string) => {
    if (err instanceof ApiError && err.status === 0) setOnline(false)
    notify(err instanceof ApiError ? err.message : fallback, 'error')
  }, [notify])

  const refreshList = useCallback(() => api.companies().then(
    (list) => { setCompanies(list); setOnline(true) },
    (err) => { if (err instanceof ApiError && err.status === 0) setOnline(false) },
  ), [])

  const loadCompany = useCallback((id: number) => {
    const ticket = ++requested.current
    return api.company(id).then(
      (data) => {
        if (ticket !== requested.current) return // une autre entreprise a été ouverte entre-temps
        setLoaded({ id, company: data, error: null })
        setOnline(true)
      },
      (err) => {
        if (ticket !== requested.current) return
        if (err instanceof ApiError && err.status === 0) setOnline(false)
        setLoaded({ id, company: null, error: err instanceof ApiError ? err.message : 'Chargement impossible.' })
      },
    )
  }, [])

  const select = useCallback((id: number | null) => {
    setNavOpen(false)
    setSelected(id)
    const hash = id === null ? '#/' : `#/entreprise/${id}`
    if (window.location.hash !== hash) window.location.hash = hash
  }, [])

  // Thème
  useEffect(() => {
    document.documentElement.dataset.theme = theme
    try { localStorage.setItem('valexia-theme', theme) } catch { /* stockage indisponible */ }
  }, [theme])

  // Démarrage, navigation par l'historique, surveillance du serveur
  useEffect(() => {
    const check = async () => {
      try {
        const h = await api.health()
        setPdftotext(h.pdftotext)
        setOnline((was) => { if (!was) void refreshList(); return true })
        setGlossary((g) => { if (!g) api.glossary().then(setGlossary).catch(() => {}); return g })
      } catch {
        setOnline(false)
      }
    }
    void check()
    void refreshList()
    api.glossary().then(setGlossary).catch(() => { /* réessayé au retour du serveur */ })
    const timer = setInterval(check, 8000)
    const onHash = () => setSelected(readHash())
    window.addEventListener('hashchange', onHash)
    return () => { clearInterval(timer); window.removeEventListener('hashchange', onHash) }
  }, [refreshList])

  useEffect(() => {
    if (selected === null) { requested.current++; return }   // abandonne un chargement en cours
    void loadCompany(selected)
  }, [selected, loadCompany])

  // Reprise automatique dès que le serveur revient
  useEffect(() => {
    if (online && selected !== null && company === null && loadError) void loadCompany(selected)
  }, [online]) // eslint-disable-line react-hooks/exhaustive-deps

  // ---------------------------------------------------------------- import de PDF
  const applyResults = (items: UploadItem[], sent: UploadItem[], results: UploadResult[]): UploadItem[] =>
    items.map((item) => {
      const index = sent.indexOf(item)
      const r = results[index]
      if (index < 0 || !r) return item
      return { ...item, state: r.status, code: r.code, message: r.message, companyId: r.company_id, entreprise: r.entreprise, exercice: r.exercice, replaced: r.replaced }
    })

  const send = async (items: UploadItem[], sent: UploadItem[], companyId: number | null, replace: boolean): Promise<UploadItem[]> => {
    setUpload({ items: items.map((i) => (sent.includes(i) ? { ...i, state: 'pending' } : i)), busy: true })
    let next: UploadItem[]
    try {
      const { results } = await api.upload(sent.map((i) => i.file), companyId, replace)
      next = applyResults(items, sent, results)
      setOnline(true)
    } catch (err) {
      if (err instanceof ApiError && err.status === 0) setOnline(false)
      const message = err instanceof ApiError ? err.message : 'Envoi impossible.'
      next = items.map((i) => (sent.includes(i) ? { ...i, state: 'error' as const, code: 'reseau', message } : i))
    }
    setUpload({ items: next, busy: false })
    return next
  }

  const finishUpload = (items: UploadItem[]) => {
    setUpload(null)
    void refreshList()
    const done = items.filter((i) => i.state === 'ok')
    if (done.length === 0) return
    const target = done.find((i) => i.companyId === selected)?.companyId ?? done[0].companyId!
    if (target === selected) void loadCompany(target)
    else select(target)
    const names = new Set(done.map((i) => i.companyId))
    notify(`${done.length} bilan${done.length > 1 ? 's' : ''} importé${done.length > 1 ? 's' : ''}${names.size > 1 ? ` dans ${names.size} entreprises` : ''}.`)
  }

  const startUpload = async (files: File[], companyId: number | null) => {
    if (files.length === 0 || upload?.busy) return
    const items: UploadItem[] = files.map((file) => {
      const base = { key: nextKey++, file }
      if (!/\.pdf$/i.test(file.name) && file.type !== 'application/pdf')
        return { ...base, state: 'error', code: 'pas_pdf', message: 'Ce fichier n’est pas un PDF.' }
      if (file.size === 0) return { ...base, state: 'error', code: 'vide', message: 'Fichier vide.' }
      if (file.size > MAX_PDF_BYTES) return { ...base, state: 'error', code: 'trop_gros', message: 'Fichier trop volumineux (plus de 30 Mo).' }
      return { ...base, state: 'pending' }
    })
    const sent = items.filter((i) => i.state === 'pending')
    if (sent.length === 0) { setUpload({ items, busy: false }); return }
    const next = await send(items, sent, companyId, false)
    if (next.every((i) => i.state === 'ok')) finishUpload(next) // rien à signaler : on va droit au tableau de bord
  }

  // ---------------------------------------------------------------- suppressions (annulables)
  const deleteCompany = async () => {
    if (!company) return
    const { id, name } = company
    try {
      await api.deleteCompany(id)
      select(null)
      await refreshList()
      notify(`« ${name} » supprimée.`, undefined, 'Annuler', async () => {
        try { await api.restoreCompany(id); await refreshList(); select(id) } catch (err) { report(err, 'Restauration impossible.') }
      })
    } catch (err) { report(err, 'Suppression impossible.') }
  }

  const deleteExercise = async (exercise: Exercise) => {
    if (!company) return
    const id = company.id
    try {
      await api.deleteExercise(exercise.id)
      await Promise.all([loadCompany(id), refreshList()])
      notify(`Exercice ${exercise.exercice} retiré.`, undefined, 'Annuler', async () => {
        try { await api.restoreExercise(exercise.id); await Promise.all([loadCompany(id), refreshList()]) } catch (err) { report(err, 'Restauration impossible.') }
      })
    } catch (err) { report(err, 'Suppression impossible.') }
  }

  const blocked = !online || !pdftotext

  return (
    <div className={`app ${navOpen ? 'nav-open' : ''}`}>
      <Sidebar companies={companies} selected={selected} onSelect={select} theme={theme} online={online}
        onToggleTheme={() => setTheme(theme === 'dark' ? 'light' : 'dark')} />
      <div className="nav-scrim" onClick={() => setNavOpen(false)} />

      <main className="main">
        <div className="topbar">
          <IconButton icon="menu" label="Ouvrir la liste des entreprises" onClick={() => setNavOpen(true)} />
          <span className="brand-name">VALEXIA</span>
        </div>

        {!online && (
          <Banner level="error" action={<Button variant="tonal" icon="refresh" onClick={() => { void refreshList(); if (selected !== null) void loadCompany(selected) }}>Réessayer</Button>}>
            <strong>Serveur VALEXIA injoignable.</strong> Relancez <code>app/run.sh</code> dans un terminal : l’interface se reconnecte toute seule.
          </Banner>
        )}
        {online && !pdftotext && (
          <Banner level="error">
            <strong>pdftotext est introuvable :</strong> aucun PDF ne peut être lu. Installez-le avec <code>sudo apt install poppler-utils</code>, puis relancez l’application.
          </Banner>
        )}

        {selected === null && <NewCompany onFiles={(files) => void startUpload(files, null)} disabled={blocked || !!upload?.busy} />}

        {selected !== null && company === null && !loadError && <Loader label="Calcul du tableau de bord…" />}

        {selected !== null && company === null && loadError && (
          <div className="empty">
            <h2>Impossible d’afficher cette entreprise</h2>
            <p>{loadError}</p>
            <div className="form-actions">
              <Button variant="filled" icon="refresh" onClick={() => { setLoaded(null); void loadCompany(selected) }}>Réessayer</Button>
              <Button onClick={() => select(null)}>Nouvelle entreprise</Button>
            </div>
          </div>
        )}

        {company && company.id === selected && (
          <Dashboard key={company.id} company={company} glossary={glossary} busy={blocked || !!upload?.busy}
            onFiles={(files) => void startUpload(files, company.id)}
            onChanged={(c) => { setLoaded({ id: c.id, company: c, error: null }); void refreshList() }}
            onDeleteCompany={() => void deleteCompany()} onDeleteExercise={(e) => void deleteExercise(e)} notify={notify} />
        )}
      </main>

      {upload && (
        <UploadDialog items={upload.items} busy={upload.busy} onClose={() => finishUpload(upload.items)}
          onReplace={(item) => void send(upload.items, [item], item.companyId ?? null, true)}
          onReroute={(item) => void send(upload.items, [item], null, false)} />
      )}
      <Snackbar snack={snack} onClose={closeSnack} />
    </div>
  )
}
