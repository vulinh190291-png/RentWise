import http from './http'
import type { ApiResponse } from '../types/api'

export type ArticleType = 'story' | 'living'
export type ArticleList = 'favorites' | 'reading-history'
export interface ArticleRef { type: ArticleType; contentId: string; updatedAt: string }
export interface ComparePlan { id: number; left: string; right: string; savedAt: string }
export interface PersonalPage<T> { items: T[]; page: number; size: number; total: number }

type Method = 'GET' | 'PUT' | 'POST' | 'DELETE'
async function send<T>(method: Method, path: string, signal: AbortSignal, data?: object, params?: object) {
  const response = await http.request<ApiResponse<T>>({ method, url: '/me/' + path, signal, data, params })
  if (!response.data.success) throw new Error('个人空间请求失败')
  return response.data.data
}

async function request<T>(method: Method, path: string, signal: AbortSignal, data?: object, params?: object) {
  const value = await send<T>(method, path, signal, data, params)
  if (value == null) throw new Error('个人空间响应缺少数据')
  return value
}

function articlePath(list: ArticleList, type: ArticleType, contentId: string) {
  return list + '/' + type + '/' + encodeURIComponent(contentId)
}

export const favoriteState = (type: ArticleType, id: string, signal: AbortSignal) =>
  request<{ saved: boolean }>('GET', articlePath('favorites', type, id), signal)

export const changeFavorite = (type: ArticleType, id: string, save: boolean, signal: AbortSignal) =>
  request<{ saved: boolean }>(save ? 'PUT' : 'DELETE', articlePath('favorites', type, id), signal)

export const readingPreference = (signal: AbortSignal) =>
  request<{ enabled: boolean }>('GET', 'reading-preference', signal)

export const setReadingPreference = (enabled: boolean, signal: AbortSignal) =>
  request<{ enabled: boolean }>('PUT', 'reading-preference', signal, { enabled })

export const recordReading = (type: ArticleType, id: string, signal: AbortSignal) =>
  request<{ recorded: boolean }>('PUT', articlePath('reading-history', type, id), signal)

export const removeReading = (type: ArticleType, id: string, signal: AbortSignal) =>
  send<unknown>('DELETE', articlePath('reading-history', type, id), signal)

export const clearReadings = (signal: AbortSignal) => send<unknown>('DELETE', 'reading-history', signal)

export const listArticles = (list: ArticleList, page: number, type: ArticleType | '', signal: AbortSignal) =>
  request<PersonalPage<ArticleRef>>('GET', list, signal, undefined, { page, size: 10, type: type || undefined })

export const listPlans = (page: number, signal: AbortSignal) =>
  request<PersonalPage<ComparePlan>>('GET', 'compare-plans', signal, undefined, { page, size: 10 })

export const savePlan = (left: string, right: string, signal: AbortSignal) =>
  request<ComparePlan>('POST', 'compare-plans', signal, { left, right })

export const removePlan = (id: number, signal: AbortSignal) =>
  send<unknown>('DELETE', 'compare-plans/' + id, signal)
