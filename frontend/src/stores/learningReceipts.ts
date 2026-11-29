import {defineStore} from 'pinia'
import {ref, watch} from 'vue'
import {useAuthStore} from './auth'
interface Receipt {kind:'诊断'|'训练'|'测评'; id:number; count:number; detail:string}
// Display-only receipts from successful API responses. Never imply full server history.
export const useLearningReceipts = defineStore('learning-receipts', () => {
 const auth = useAuthStore()
 const receipts = ref<Receipt[]>([])
 watch(() => auth.token, () => { receipts.value = [] }, {flush:'sync'})
 function record(owner:string|null, receipt:Receipt) {
  if (!owner || owner !== auth.token) return
  receipts.value = [receipt, ...receipts.value.filter(r => r.kind !== receipt.kind || r.id !== receipt.id)].slice(0,20)
 }
 return {receipts, record}
})
