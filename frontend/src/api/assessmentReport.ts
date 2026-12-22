import { isAxiosError } from 'axios'
import http from './http'
import type { ApiResponse, RiskTopic, UserProfileResponse } from '../types/api'

export interface AssessmentReport {
  sessionId: number
  profileRevision: number
  topics: UserProfileResponse['topics']
}

type ReportResult = { status: 'saved'; data: AssessmentReport } | {
  status: 'empty' | 'missing' | 'pending' | 'forbidden' | 'conflict' | 'syncing' | 'disabled' | 'unavailable' | 'unknown'
}
const expectedTopics = new Set<RiskTopic>([
  'DEPOSIT_RETURN', 'EARLY_TERMINATION', 'REPAIR_RESPONSIBILITY', 'COST_BEARING', 'BREACH_LIABILITY',
])

// Never substitute the user's current profile for a missing or incomplete report.
function isComplete(report: AssessmentReport | null, id: number): report is AssessmentReport {
  return report?.sessionId === id && Number.isSafeInteger(report.profileRevision) && report.profileRevision > 0 &&
    Array.isArray(report.topics) && report.topics.length === expectedTopics.size &&
    report.topics.every(t => expectedTopics.has(t?.topic) && typeof t.topicName === 'string' && t.topicName.trim() &&
      Number.isInteger(t.masteryScore) && t.masteryScore >= 0 && t.masteryScore <= 100) &&
    new Set(report.topics.map(t => t.topic)).size === expectedTopics.size
}

export async function requestReport(id: number, method: 'GET' | 'POST', signal: AbortSignal): Promise<ReportResult> {
  const unavailable = method === 'POST' ? 'unknown' : 'unavailable'
  try {
    const response = await http.request<ApiResponse<AssessmentReport>>({
      url: `/me/assessments/${id}/report`, method, signal,
    })
    if (response.status === 202) return { status: 'pending' }
    const envelope = response.data
    if (response.status === 200 && envelope?.success === true && isComplete(envelope.data, id)) {
      return { status: 'saved', data: envelope.data }
    }
    return { status: unavailable }
  } catch (error) {
    switch (isAxiosError(error) && error.response?.status) {
      case 401:
      case 403: return { status: 'forbidden' }
      case 404: return { status: method === 'GET' ? 'empty' : 'missing' }
      case 409: return { status: 'conflict' }
      case 425: return { status: 'syncing' }
      case 503: return { status: 'disabled' }
      default: return { status: unavailable }
    }
  }
}
