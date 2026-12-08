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
  <summary>算一算我的居住预算</summary>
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
.budget{margin:1.5rem 0 2.5rem;border-block:1px solid var(--rw-line);padding:1rem 0}
summary{min-height:44px;align-content:center;font-size:1.2rem;font-weight:600;cursor:pointer}
p{max-width:54em;line-height:1.8;color:var(--rw-muted)}
.inputs,.totals{display:grid;gap:1rem;grid-template-columns:repeat(auto-fit,minmax(min(100%,13rem),1fr));margin-block:1.5rem}
label{display:grid;gap:.4rem}input,button{font:inherit;min-height:44px;padding:.5rem .75rem;color:var(--rw-ink);border:1px solid var(--rw-line);border-radius:8px;background:var(--rw-surface)}input{min-width:0}input[aria-invalid=true]{border-color:#97523a}
.field-error{margin:.35rem 0 0;color:var(--rw-ink)}
dd{margin:.4rem 0;font-size:1.25rem;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
ul{display:flex;flex-wrap:wrap;gap:.5rem 1.5rem;padding:0;list-style:none}
</style>
