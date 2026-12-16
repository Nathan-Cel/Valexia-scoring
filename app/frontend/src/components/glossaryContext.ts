// Contexte du glossaire cliquable : données et actions partagées par tous les termes de l'interface.
import { createContext, useContext } from 'react'
import type { Exercise, Glossary, PdfTarget, RatioMeta } from '../api'

export interface GlossaryApi {
  glossary: Glossary | null
  exercise: Exercise | null
  catalog: RatioMeta[]
  open: (key: string, anchor: HTMLElement) => void
  onOpenRatio: (id: string) => void
  onEditParam: (key: string) => void
  onShowInPdf: (target: PdfTarget) => void
}

export const Ctx = createContext<GlossaryApi | null>(null)

export function useGlossary() {
  const ctx = useContext(Ctx)
  if (!ctx) throw new Error('useGlossary hors de GlossaryProvider')
  return ctx
}
