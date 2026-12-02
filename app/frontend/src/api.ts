// Client de l'API locale : types et appels, avec des messages d'erreur lisibles par l'utilisateur.

export type Unit = 'pct' | 'x' | 'days' | 'eur' | 'months'
export type Status = 'ok' | 'missing' | 'not_significant'
export type Rating = 'good' | 'medium' | 'bad'
export type ParamKey = 'PRIX' | 'WACC' | 'FCF_PREV'

export interface CompanySummary {
  id: number
  siret: string
  name: string
  exercices: number[]
}

export interface RatioMeta {
  id: string
  name: string
  family: string
  formula: string
  unit: Unit
  sense: 'up' | 'down' | 'neutral'
  priority: 'P1' | 'P2' | 'P3'
  benchmark: string | null
  source: string
  requested: boolean
  famille: string
  seuils: [number, number] | null
}

export type TermUnit = Unit | 'count' | 'number' | 'eur_list'

export interface Term {
  key: string
  label: string
  kind: 'donnee' | 'agregat' | 'parametre' | 'ratio'
  definition: string | null
  unit: TermUnit
  formula?: string
  liasse?: string
  saisissable?: boolean
}

export interface Family {
  id: string
  title: string
  question: string
  headline: string
  name: string
}

export interface Glossary {
  terms: Record<string, Term>
  families: Family[]
}

export interface ValueSource {
  value: number | number[] | null
  code?: string | null
  document?: string | null
  note?: string | null
  page?: number
  pdf_exercise?: number
}

export interface RatioInput {
  key: string
  label: string
  value: number | number[] | null
  code?: string
  document?: string
  note?: string
}

export interface RatioValue {
  status: Status
  value: number | null
  message: string | null
  missing_key: string | null
  missing_label: string | null
  saisissable: boolean
  saisie: 'parametre' | 'donnee' | null
  rating: Rating | null
  inputs: RatioInput[]
  version: string
}

export interface Note {
  level: 'error' | 'warning' | 'info'
  code: string
  message: string
}

export interface Segment {
  label: string
  value: number
}

export interface LiasseLine {
  label: string
  valeur?: number | null
  brut?: number
  amort?: number
  net?: number
  page?: number | null
}

export interface OverrideChange {
  key: string
  ancienne: number | null
  nouvelle: number | null
  motif: string | null
  created_at: string
}

export type ScoreClass = 'A' | 'B' | 'C' | 'D' | 'E'

export interface FamilyScore {
  id: string
  nom: string
  poids: number
  note: number | null
  ratios_notes: number
  ratios_notables: number
}

export interface ValexiaScore {
  score: number | null
  classe: ScoreClass | null
  appreciation: string | null
  recommandation: string
  confiance: number
  indicatif: boolean
  score_avant_plafond: number | null
  plafonds: string[]
  note_prix: number | null
  version: string
  familles: FamilyScore[]
  notes_p1: NoteP1[]
  completude: number
  confiance_detail: ConfidenceDetail
}

export type ConfidenceDimension = 'completude' | 'fiabilite' | 'coherence' | 'actualite'

/** Confidence Score à 4 dimensions (module_score/confiance.py). */
export interface ConfidenceDetail {
  score: number
  niveau: 'elevee' | 'satisfaisante' | 'indicative' | 'insuffisante'
  libelle: string
  dimensions: Record<ConfidenceDimension, number>
  poids: Record<ConfidenceDimension, number>
  controles: { id: string; libelle: string; statut: 'ok' | 'echec' | 'non_verifiable'; detail: string; bloquant: boolean }[]
  bloquants: string[]
  remarques: string[]
  version: string
}

export interface Exercise {
  score: ValexiaScore
  id: number
  exercice: number
  date_cloture: string
  duree_mois: number | null
  fichier: string
  n1_id: number | null
  notes: Note[]
  counts: Record<Status, number>
  kpis: Record<KpiKey, number | null>
  sig: { key: string; label: string; value: number | null }[]
  structure: { actif: Segment[]; passif: Segment[]; total_actif: number; total_passif: number }
  ratios: Record<string, RatioValue>
  values: Record<string, ValueSource>
  overrides: Record<string, number>
  overrides_history: OverrideChange[]
  ebe: EbeView
  pages: Record<string, number | null>
  limites: { niveau: 'error' | 'warning' | 'info'; texte: string }[]
  liasse: Record<'actif' | 'passif' | 'compte_resultat' | 'annexes', Record<string, LiasseLine>>
}

/** plan de financement de la reprise (SCRUM-106) */
export type FinKey = 'APPORT' | 'DETTE_ACQ' | 'TAUX_DETTE' | 'DUREE_DETTE' | 'CREDIT_VENDEUR' | 'DUREE_CV' | 'BESOIN_BFR' | 'INVEST_REPRISE'

export interface Params extends Record<FinKey, number | null> {
  PRIX: number | null
  WACC: number | null
  FCF_PREV: number[] | null
}

/** valorisation approfondie et faisabilité du financement (module_valorisation) */
export interface Valorisation {
  prix_titres: number
  dette_nette: number | null
  valeur_entreprise: number | null
  multiples: { ebe: string; montant: number | null; prix_sur_ebe: number | null; ve_sur_ebe: number | null }[]
  van: {
    taux: number; flux: { annee: number; flux: number; facteur: number; actualise: number }[]
    somme_actualisee: number; investissement: number; van: number; tri: number | null
  } | null
  financement?: {
    besoins: { prix: number; bfr: number; investissements: number; total: number }
    ressources: { apport: number; dette: number; credit_vendeur: number; total: number }
    service_dette: number; cash_flow_disponible: number | null; dscr: number | null; levier: number | null
    controles: { libelle: string; ok: boolean | null; detail: string }[]
    faisable: boolean
  }
}

export interface Company {
  id: number
  name: string
  siret: string
  params: Params
  catalog: RatioMeta[]
  exercises: Exercise[]
  resume: ExecutiveSummary | null
  ebe_normatif: EbeNormatif | null
  valorisation: Valorisation | null
  categories_retraitement: Record<string, string>
}

export type RetraitementStatut = 'propose' | 'valide' | 'rejete'

export interface Retraitement {
  id: number
  categorie: string
  libelle: string
  montant: number
  source: string | null
  justification: string | null
  statut: RetraitementStatut
  created_at: string
  updated_at: string
}

/** EBE comptable, retraitements et tableau de passage d'un exercice (module_ratios/retraitements.py). */
export interface EbeView {
  ebe_comptable: number | null
  lignes: { id: number; categorie: string; libelle: string; montant: number }[]
  total_retraitements: number
  ebe_retraite: number | null
  en_attente: number
  en_attente_montant: number
  retraitements: Retraitement[]
  multiples: { taux_ebe_retraite: number | null; prix_sur_ebe_retraite: number | null; ve_sur_ebe_retraite: number | null }
}

export interface EbeNormatif {
  exercices: number[]
  ponderation: number[]
  moyenne_ponderee: number
  moyenne_simple: number
  dernier: number
  alerte: string | null
}

export type RetraitementInput = Partial<Pick<Retraitement, 'categorie' | 'libelle' | 'montant' | 'source' | 'justification' | 'statut'>>

export type KpiKey = 'CA' | 'EBE' | 'RN' | 'TRESO_NETTE' | 'CP' | 'CAF' | 'FCF' | 'DETTE_NETTE'

export interface NoteP1 { id: string; nom: string; famille: string; note: number; valeur: number | null }

export type TrendLevel = 'amelioration_forte' | 'amelioration' | 'stable' | 'degradation' | 'degradation_forte'

/** Executive Summary du dernier exercice (règles provisoires, calculées par le serveur). */
/** Alerte du Risk Engine (module_risques, SCRUM-99) */
export interface Alerte {
  niveau: 'critical' | 'major' | 'warning'
  code: string
  titre: string
  explication: string
  donnees: { cle: string; exercice: number; valeur: number }[]
  verification: string
}

export interface ExecutiveSummary {
  exercice: number
  nb_exercices: number
  scores: { exercice: number; score: number | null; classe: ScoreClass | null }[]
  /** score global sur les 3 derniers exercices (SCRUM-95) ; null si le dernier exercice n'a pas de score */
  score_global: {
    score: number
    classe: ScoreClass
    appreciation: string
    moyenne: number
    moyenne_variante: number
    exercices: number[]
    poids: number[]
    regle: string | null
  } | null
  tendance: {
    depuis: number
    delta: number | null
    niveau: TrendLevel | null
    solde: number
    signal: number
    signaux: { key: string; label: string; sens: 'hausse' | 'baisse'; qualite: 'good' | 'bad'; avant: number; apres: number }[]
    ruptures: string[]
  } | null
  confiance: number
  indicatif: boolean
  forces: NoteP1[]
  risques: ({ type: 'alerte' } & Alerte | ({ type: 'ratio' } & NoteP1))[]
  verifications: { texte: string; source: string }[]
  seuils: { force: number; risque: number }
}

export interface UploadResult {
  filename: string
  status: 'ok' | 'error' | 'doublon'
  code?: string
  message?: string
  company_id?: number
  entreprise?: string
  siret?: string
  exercice?: number
  created?: boolean
  replaced?: boolean
  notes?: Note[]
}

export interface LocateCandidate {
  page: number
  position: 'haut' | 'milieu' | 'bas'
  texte: string
  score: number
  intitule: string
  montants: number[]
}

export interface LocateResult {
  key: string
  n1: boolean
  recherche: string[]
  hors_bilan: string | null
  composition: string[]
  fichier: string
  candidats: LocateCandidate[]
}

export class ApiError extends Error {
  status: number // 0 : serveur injoignable
  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(path, init)
  } catch {
    throw new ApiError('Serveur VALEXIA injoignable. Vérifiez que l’application est lancée (app/run.sh).', 0)
  }
  let body: unknown = null
  try {
    body = await response.json()
  } catch {
    // réponse non JSON (proxy, serveur arrêté pendant la requête...)
  }
  if (!response.ok) {
    const detail = (body as { detail?: unknown } | null)?.detail
    let message = `Erreur ${response.status}.`
    if (typeof detail === 'string') message = detail
    else if (Array.isArray(detail)) message = 'Données invalides : ' + detail.map((d) => d?.msg ?? '').join(' ; ')
    else if (response.status >= 500) message = 'Serveur VALEXIA injoignable ou en erreur.'
    throw new ApiError(message, response.status >= 502 ? 0 : response.status)
  }
  return body as T
}

const json = (method: string, body?: unknown): RequestInit => ({
  method,
  headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
  body: body === undefined ? undefined : JSON.stringify(body),
})

/** Chiffre citable du rapport IA : le texte le cite par sa référence ({{CA_2025}}), l'interface le rend cliquable. */
export interface ReportRef {
  id: string
  libelle: string
  exercice: number | null
  brut: number
  unite: Unit
  valeur: string
  nature: 'donnee' | 'agregat' | 'ratio' | 'score' | 'famille'
  /** clé du glossaire (CA, EBE, R02.4...) ou SCORE, SCORE_GLOBAL, CONFIANCE, identifiant de famille */
  cle: string
  exercise_id: number
  page: number | null
  pdf_exercise: number | null
  appreciation: Rating | null
}

export interface ReportPoint { titre: string; detail: string }

/** rapport financier rédigé par IA (SCRUM-100) */
export interface AiReport {
  rapport: {
    titre: string
    synthese: string
    points_forts: ReportPoint[]
    points_de_vigilance: (ReportPoint & { gravite: 'critique' | 'majeur' | 'attention' })[]
    analyse: { theme: string; tendance: 'amelioration' | 'stable' | 'degradation' | 'contraste'; analyse: string }[]
    questions_cedant: string[]
    documents_a_demander: string[]
    prochaines_actions: string[]
  }
  references: Record<string, ReportRef>
  controle: { references_inconnues: string[]; nombres_non_verifies: string[] }
  entreprise: string
  exercices: number[]
  recommandation: string
  modele: string
  genere_le: string
  markdown: string
  filename: string
}

/** Donnée (ou ligne de liasse) à montrer surlignée dans son PDF. */
export interface PdfTarget {
  exerciseId: number
  key?: string
  section?: string
  code?: string
  column?: string
  title: string
}

export interface HighlightBox { x0: number; y0: number; x1: number; y1: number; kind: 'value' | 'label' | 'code'; code: string }

export interface HighlightResult {
  page: number
  width: number
  height: number
  boxes: HighlightBox[]
  codes: { code: string; label: string | null; value: number | null }[]
  form: string | null
  fichier: string
  exercice: number | null
}

export const MAX_PDF_BYTES = 30 * 1024 * 1024

export const api = {
  glossary: () => request<Glossary>('/api/glossaire'),
  health: () => request<{ ok: boolean; pdftotext: boolean }>('/api/health'),
  companies: () => request<CompanySummary[]>('/api/companies'),
  company: (id: number) => request<Company>(`/api/companies/${id}`),
  patchCompany: (id: number, body: { name?: string; params?: Params }) =>
    request<Company>(`/api/companies/${id}`, json('PATCH', body)),
  deleteCompany: (id: number) => request(`/api/companies/${id}`, json('DELETE')),
  restoreCompany: (id: number) => request(`/api/companies/${id}/restore`, json('POST')),
  deleteExercise: (id: number) => request(`/api/exercises/${id}`, json('DELETE')),
  restoreExercise: (id: number) => request(`/api/exercises/${id}/restore`, json('POST')),
  upload: (files: File[], companyId: number | null, replace = false) => {
    const form = new FormData()
    files.forEach((f) => form.append('files', f))
    if (companyId !== null) form.append('company_id', String(companyId))
    if (replace) form.append('replace', 'true')
    return request<{ results: UploadResult[] }>('/api/upload', { method: 'POST', body: form })
  },
  locate: (exerciseId: number, key: string) =>
    request<LocateResult>(`/api/exercises/${exerciseId}/locate?key=${encodeURIComponent(key)}`),
  setOverride: (exerciseId: number, key: string, value: number | null, motif?: string) =>
    request<Company>(`/api/exercises/${exerciseId}/overrides`, json('PATCH', { key, value, motif: motif || null })),
  addRetraitement: (exerciseId: number, body: RetraitementInput) =>
    request<Company>(`/api/exercises/${exerciseId}/retraitements`, json('POST', body)),
  patchRetraitement: (id: number, body: RetraitementInput) => request<Company>(`/api/retraitements/${id}`, json('PATCH', body)),
  deleteRetraitement: (id: number) => request<Company>(`/api/retraitements/${id}`, json('DELETE')),
  highlight: (t: PdfTarget) => {
    const q = new URLSearchParams()
    for (const k of ['key', 'section', 'code', 'column'] as const) if (t[k]) q.set(k, t[k]!)
    return request<HighlightResult>(`/api/exercises/${t.exerciseId}/highlight?${q}`)
  },
  pageImageUrl: (exerciseId: number, page: number) => `/api/exercises/${exerciseId}/pages/${page}.png`,
  pdfUrl: (exerciseId: number, page?: number) => `/api/exercises/${exerciseId}/pdf` + (page ? `#page=${page}` : ''),
  /** rapport financier rédigé par IA (SCRUM-100) : appel payant, à la demande */
  rapport: (companyId: number) => request<AiReport>(`/api/companies/${companyId}/rapport`, json('POST')),
  /** le rapport déjà rédigé, mis en page en PDF par le serveur (sans nouvel appel au modèle) */
  rapportPdf: async (companyId: number, report: AiReport): Promise<Blob> => {
    let response: Response
    try {
      response = await fetch(`/api/companies/${companyId}/rapport/pdf`,
        json('POST', { rapport: report.rapport, modele: report.modele, genere_le: report.genere_le }))
    } catch {
      throw new ApiError('Serveur VALEXIA injoignable. Vérifiez que l’application est lancée (app/run.sh).', 0)
    }
    if (!response.ok) {
      const detail = await response.json().then((b) => b?.detail, () => null)
      throw new ApiError(typeof detail === 'string' ? detail : `Création du PDF impossible (erreur ${response.status}).`, response.status)
    }
    return response.blob()
  },
  csvUrl: (companyId: number, exerciseId?: number) =>
    `/api/companies/${companyId}/export.csv` + (exerciseId ? `?exercise_id=${exerciseId}` : ''),
}
