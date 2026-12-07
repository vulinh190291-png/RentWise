import http from './http'
import type {ApiResponse,Difficulty,RiskTopic} from '../types/api'

export type Source = 'DIAGNOSIS'|'TRAINING'|'ASSESSMENT'
export interface AnswerFact {
  id:number; source:Source; topic:RiskTopic; difficulty:Difficulty; correct:boolean
  answeredAt:string; caseId:number; sessionId:number|null
}
export interface HistoryPage { page:number; size:number; total:number; items:AnswerFact[] }
export interface HistoryStats {total:number; correct:number; incorrect:number}
export interface AnswerDetail {
  record:AnswerFact; selectedClarify:boolean|null
  currentCase:{clauseText:string;question:string;explanation:string;followUpQuestion:string}|null
}

async function read<T>(path:string,signal:AbortSignal,params?:Record<string,string|number>){
  const {data}=await http.get<ApiResponse<T>>('/learning/history'+path,{params,signal})
  if(!data.success || data.data==null)throw new Error('无法读取学习记录')
  return data.data
}
export const readHistory=(params:Record<string,string|number>,signal:AbortSignal)=>read<HistoryPage>('',signal,params)
export const readStats=(signal:AbortSignal)=>read<HistoryStats>('/stats',signal)
export const readDetail=(id:number,signal:AbortSignal)=>read<AnswerDetail>('/'+id,signal)
