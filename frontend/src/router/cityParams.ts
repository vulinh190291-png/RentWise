import type {LocationQuery} from 'vue-router'
export function cityParam(value:unknown, allowed:string[]):string|undefined {
 return typeof value==='string' && allowed.includes(value) ? value : undefined
}
export function comparePair(query:LocationQuery, allowed:string[]) {
 const fallback=allowed.includes('beijing')?'beijing':allowed[0]??''
 const left=cityParam(query.left,allowed)??fallback
 const rightCandidate=cityParam(query.right,allowed)
 const right=rightCandidate && rightCandidate!==left ? rightCandidate : (allowed.find(id=>id==='shanghai'&&id!==left)??allowed.find(id=>id!==left)??'')
 const invalid=(query.left!==undefined&&!cityParam(query.left,allowed)) || (query.right!==undefined&&!rightCandidate) || (rightCandidate===left)
 return {left,right,invalid}
}
