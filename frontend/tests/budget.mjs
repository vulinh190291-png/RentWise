import assert from 'node:assert/strict'
import {calculateBudget} from '../src/data/budget.ts'
const sample = {income:'5000',rent:'1800',living:'900.50',transport:'100',utilities:'199.50',deposit:'1800',moving:'300'}
const r=calculateBudget(sample)
assert.equal(r.kind,'ready')
assert.equal(r.expenses,300000)
assert.equal(r.balance,200000)
assert.equal(r.moveIn,390000)
assert.equal(r.rentPercent,36)
assert.equal(r.shares.length,4)
assert.equal(r.shares.reduce((a,b)=>a+b,0),100)
assert.equal(calculateBudget({...sample,income:'0'}).rentPercent,null)
assert.equal(calculateBudget({...sample,income:'0'}).balance,-300000)
assert.equal(calculateBudget({...sample,deposit:'',moving:''}).moveIn,180000)
assert.equal(calculateBudget({...sample,rent:''}).kind,'incomplete')
for(const bad of ['-2','NaN','1e3','12.345','1,000','99999999999999'])assert.equal(calculateBudget({...sample,rent:bad}).kind,'invalid')
const zero=calculateBudget(Object.fromEntries(Object.keys(sample).map(k=>[k,'0'])))
assert.equal(zero.kind,'ready');assert.deepEqual(zero.shares,[null,null,null,null])
console.log('Budget arithmetic and boundary cases passed')
