import { isAxiosError } from 'axios'
import type { ApiResponse } from '../types/api'

export function readSyncedResult<T extends { sessionId: number; syncStatus: 'SYNCED' }>(
    envelope: ApiResponse<T>, sessionId: number,
): T {
    const result = envelope?.data
    if (envelope?.success !== true || result?.syncStatus !== 'SYNCED' || result.sessionId !== sessionId) {
        throw new Error('无法确认本次完成结果')
    }
    return result
}

export interface CompletionNotice {
    kind: 'pending' | 'unknown' | 'rejected'
    message: string
    factsConfirmed: boolean
}

export function completionNotice(error: unknown, factsConfirmed = false): CompletionNotice {
    const response = isAxiosError(error) ? error.response : undefined
    const status = response?.status
    const envelope = response?.data
    const data = envelope?.data
    if (status && [502, 503, 504].includes(status) && envelope?.success === false &&
        data?.factsCommitted === true && data.syncStatus === 'PENDING' &&
        data.recoveryAction === 'REPLAY_SAME_REQUEST_OR_RECOVER_OUTBOX') {
        return { kind: 'pending', factsConfirmed: true, message: '答案已保存，结果正在同步。' }
    }
    if (status && status >= 400 && status < 500 && status !== 408) {
        const reason = typeof envelope?.message === 'string' && envelope.message
            ? envelope.message : '服务端拒绝了本次请求。'
        return { kind: 'rejected', factsConfirmed, message: `提交被拒绝（${status}）。${reason}` }
    }
    const message = factsConfirmed
        ? '答案已保存，本次暂时无法确认同步结果。'
        : '暂时无法确认提交结果。'
    return { kind: 'unknown', factsConfirmed, message }
}
