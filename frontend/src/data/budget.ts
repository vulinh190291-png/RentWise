export const budgetFields = [
  ['income','每月实际到手收入'], ['rent','每月房租'], ['living','每月日常生活消费'],
  ['transport','每月交通通勤费用'], ['utilities','每月水电及其他固定费用'],
  ['deposit','入住押金（选填）'], ['moving','一次性搬家费用（选填）'],
] as const
type Field = typeof budgetFields[number][0]
export type BudgetInputs = Record<Field, string>
type BudgetResult = {kind:'incomplete'} | {kind:'invalid';field: Field} | {
  kind:'ready';expenses:number; balance:number; moveIn:number;rentPercent:number|null; shares:(number|null)[]
}
export const emptyBudget = ():BudgetInputs => ({income:'',rent:'',living:'',transport:'',utilities:'',deposit:'',moving:''})

// Amounts are integer fen throughout. Accept ordinary decimal notation only.
export function calculateBudget(raw:BudgetInputs):BudgetResult {
  const cents={} as Record<Field,number>
  let missing=false
  for(const [key] of budgetFields){
    const value=raw[key].trim()
    if (!value){ if (key!=='deposit' && key!=='moving') missing=true; cents[key]=0; continue }
    if (!/^\d{1,10}(?:\.\d{1,2})?$/.test(value)) return {kind:'invalid',field:key}
    const [yuan,fraction='']=value.split('.')
    cents[key]=Number(yuan)*100+Number(fraction.padEnd(2,'0'))
  }
  if (missing) return {kind:'incomplete'}
  const parts=[cents.rent,cents.living,cents.transport,cents.utilities]
  const expenses=parts.reduce((sum,n)=>sum+n,0)
  return {kind:'ready',expenses,balance:cents.income-expenses,moveIn:cents.rent+cents.deposit+cents.moving,
    rentPercent:cents.income?100*cents.rent/cents.income:null,shares:parts.map(n=>expenses?100*n/expenses:null)}
}
