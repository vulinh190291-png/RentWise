<script setup lang="ts">
import {computed,reactive} from 'vue'
import {budgetFields,calculateBudget,emptyBudget} from '../../data/budget'
const values=reactive(emptyBudget())
const result=computed(()=>calculateBudget(values))
const invalidField=computed(()=>result.value.kind==='invalid'?result.value.field:undefined)
const number=new Intl.NumberFormat('zh-CN',{minimumFractionDigits:2,maximumFractionDigits:2})
const yuan=(fen:number)=>number.format(fen/100)+' 元'
const ratio=(n:number|null)=>n===null?'无可计算比例':n.toLocaleString('zh-CN',{maximumFractionDigits:1})+'%'
</script>

<template>
<details class="budget">
  <summary>
    <span class="budget-title">算一算我的居住预算</span>
    <span class="budget-caption">按个人收支估算每月结余和入住资金。</span>
    <span class="budget-toggle" aria-hidden="true"></span>
  </summary>
  <p>只填写自己的金额，单位为元。每项月度费用分开填写，没有支出可填 0。输入仅用于本页计算，离开后不会保存。</p>
  <div class="inputs">
    <div v-for="[key,label] in budgetFields" :key="key">
      <label>{{label}}
        <input v-model="values[key]" type="text" inputmode="decimal" autocomplete="off"
               :aria-invalid="invalidField===key"
               :aria-describedby="invalidField===key ? 'budget-error-'+key : undefined" />
      </label>
      <p v-if="invalidField===key" :id="'budget-error-'+key" class="field-error" role="status">请输入非负金额，整数最多十位，最多两位小数。</p>
    </div>
  </div>
  <div aria-live="polite" aria-atomic="true">
    <p v-if="result.kind==='incomplete'">填写收入和四项月度费用后可查看预算。</p>
    <template v-else-if="result.kind==='ready'">
      <dl class="totals">
        <div><dt>每月总支出</dt><dd>{{yuan(result.expenses)}}</dd></div>
        <div><dt>每月结余</dt><dd>{{yuan(result.balance)}}</dd></div>
        <div><dt>房租占到手收入</dt><dd>{{ratio(result.rentPercent)}}</dd></div>
        <div><dt>入住时需备资金</dt><dd>{{yuan(result.moveIn)}}</dd></div>
      </dl>
      <p>按首月房租、押金、搬家费合计准备。押金是可能返还的资金占用，搬家费是一次性消费，两项均未计入每月总支出。</p>
      <h3>月度费用构成</h3>
      <ul><li v-for="(name,i) in ['房租','生活消费','交通通勤','水电及其他固定费用']" :key="name">{{name}} · {{ratio(result.shares[i]??null)}}</li></ul>
    </template>
  </div>
  <button type="button" @click="Object.assign(values,emptyBudget())">清空预算</button>
</details>
</template>

<style scoped>
.budget {
  --inset: clamp(18px, 2.6vw, 36px);
  margin-bottom: clamp(32px, 4vw, 52px);
  padding-inline: var(--inset);
  background: #e8ece4;
  border-radius: var(--rw-radius);
}
.budget[open] { padding-bottom: var(--inset); }
summary {
  display: grid;
  grid-template-columns: auto 1fr auto;
  align-items: center;
  gap: 6px 28px;
  list-style: none;
  padding: 24px var(--inset);
  margin-inline: calc(-1 * var(--inset));
  border-radius: inherit;
  cursor: pointer;
}
summary::-webkit-details-marker { display: none; }
.budget-title { font-size: clamp(21px, 2vw, 28px); font-weight: 500; line-height: 1.45; letter-spacing: -.025em; }
.budget-caption { font-size: 14px; line-height: 1.7; color: #50594c; }
.budget-toggle {
  display: grid;
  place-items: center;
  width: 40px;
  aspect-ratio: 1;
  border: 1px solid #889384;
  border-radius: 50%;
  transition: color var(--rw-fast), background var(--rw-fast);
}
.budget-toggle::before, .budget-toggle::after {
  content: '';
  grid-area: 1 / 1;
  width: 16px;
  height: 2px;
  background: currentColor;
}
.budget-toggle::after { transform: rotate(90deg); }
[open] .budget-toggle::after { display: none; }
summary:is(:hover, :focus-visible) .budget-toggle { color: var(--rw-surface); background: var(--rw-ink); }
.budget[open] summary { border-bottom: 1px solid #cad1c5; border-bottom-right-radius: 0; border-bottom-left-radius: 0; }
@media(max-width: 860px) {
  summary { grid-template-columns: 1fr auto; column-gap: 12px; padding-block: 18px; }
  .budget-toggle { grid-area: 1 / 2; width: 32px; }
  .budget-caption { grid-column: 1 / -1; font-size: 13px; text-wrap: pretty; }
}
p{max-width:54em;line-height:1.8;color:var(--rw-muted)}
.inputs,.totals{display:grid;gap:1rem;grid-template-columns:repeat(auto-fit,minmax(min(100%,13rem),1fr));margin-block:1.5rem}
label{display:grid;gap:.4rem}input,button{font:inherit;min-height:44px;padding:.5rem .75rem;color:var(--rw-ink);border:1px solid var(--rw-line);border-radius:8px;background:var(--rw-surface)}input{min-width:0}input[aria-invalid=true]{border-color:#97523a}
.field-error{margin:.35rem 0 0;color:var(--rw-ink)}
dd{margin:.4rem 0;font-size:1.25rem;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
ul{display:flex;flex-wrap:wrap;gap:.5rem 1.5rem;padding:0;list-style:none}
</style>
