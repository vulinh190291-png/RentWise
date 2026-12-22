import type { CaseView, TrainingAnswerRequest } from '../types/api'

const key = 'rentwise_training_pending_submission'

export interface PendingTraining {
  ownerId: number
  request: TrainingAnswerRequest
  trainingCase: CaseView
}

export const hasPendingTraining = () => sessionStorage.getItem(key) !== null
export const clearPendingTraining = () => sessionStorage.removeItem(key)

export function readPendingTraining(ownerId: number): PendingTraining | null {
  const raw = sessionStorage.getItem(key)
  if (raw === null) return null
  try {
    const saved = JSON.parse(raw) as PendingTraining
    const { request, trainingCase } = saved
    if (Number.isSafeInteger(ownerId) && ownerId > 0 && saved.ownerId === ownerId &&
        Number.isSafeInteger(request.caseId) && request.caseId > 0 && request.caseId === trainingCase.caseId &&
        typeof request.requestId === 'string' && /^[a-f\d]{8}-(?:[a-f\d]{4}-){3}[a-f\d]{12}$/i.test(request.requestId) &&
        typeof request.selectedClarify === 'boolean' &&
        typeof trainingCase.question === 'string' && typeof trainingCase.clauseText === 'string' &&
        typeof trainingCase.topic === 'string' && typeof trainingCase.difficulty === 'string') {
      const { requestId, caseId, selectedClarify } = request
      return { ownerId, request: { requestId, caseId, selectedClarify }, trainingCase }
    }
  } catch {
    // Ignore malformed or legacy submissions that cannot prove ownership.
  }
  clearPendingTraining()
  return null
}

export function savePendingTraining(ownerId: number, item: CaseView, selectedClarify: boolean): PendingTraining {
  const { caseId, topic, difficulty, clauseText, question } = item
  // A committed answer can change the next recommendation even if its response is lost.
  // Keep only the original question and exact request, never the JWT, feedback or profile.
  const pending = {
    ownerId,
    request: { requestId: crypto.randomUUID(), caseId, selectedClarify },
    trainingCase: { caseId, topic, difficulty, clauseText, question },
  }
  sessionStorage.setItem(key, JSON.stringify(pending))
  return pending
}
