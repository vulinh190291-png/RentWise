<script setup lang="ts">
import {ref,watch,onMounted,onBeforeUnmount} from 'vue'
const props=defineProps<{src:string;alt:string;width:number;height:number;author:string;source:string;license:string;licenseUrl:string;note:string;priority?:boolean}>()
const failed=ref(false),frame=ref<HTMLElement>()
const ready=ref(!!props.priority || typeof IntersectionObserver==='undefined')
let observer:IntersectionObserver|undefined
onMounted(()=>{
 if(ready.value || !frame.value)return
 observer=new IntersectionObserver(entries=>{
  if(entries.some(entry=>entry.isIntersecting)){ready.value=true;observer?.disconnect()}
 },{rootMargin:'0px',threshold:0})
 observer.observe(frame.value)
})
onBeforeUnmount(()=>observer?.disconnect())
watch(()=>props.src,()=>failed.value=false)
</script>
<template><figure ref="frame"><img v-if="!failed" :src="ready?src:undefined" :aria-busy="!ready" :style="{'--photo-ratio':width+'/'+height}" :alt="alt" :width="width" :height="height" :loading="priority?'eager':'lazy'" :fetchpriority="priority?'high':'auto'" @error="failed=true"><div v-else class="fallback" :style="{'--photo-ratio':width+'/'+height}" role="status">摄影暂时无法加载，文字内容仍可阅读。</div><figcaption><span>{{note}}</span><span><a :href="source" target="_blank" rel="noopener noreferrer">{{author}} · 作品来源 ↗</a> / <a :href="licenseUrl" target="_blank" rel="noopener noreferrer">{{license}} ↗</a></span></figcaption></figure></template>
<style scoped>figure{margin:0;min-width:0}img{display:block;width:100%;height:auto;aspect-ratio:var(--photo-ratio);transition:opacity var(--rw-fast)}figcaption{display:flex;flex-wrap:wrap;justify-content:space-between;gap:6px 16px;font-size:13px;line-height:1.8;color:#66645f;padding-top:12px}figcaption a{color:inherit;text-underline-offset:3px}.fallback{width:100%;aspect-ratio:var(--photo-ratio);min-height:0;background:#e9e6df;display:grid;place-items:center;padding:24px;font-size:14px}
@media(max-width:767px){
 figcaption{font-size:13px;line-height:1.7;gap:4px;padding-top:10px;overflow-wrap:anywhere}
 figcaption>span{display:block;width:100%}
 figcaption a{display:inline-flex;align-items:center;min-height:44px;max-width:100%}
}
img[aria-busy=true]{visibility:hidden}
@media(hover:hover){figure:hover img{opacity:.94}}
@media(prefers-reduced-motion:reduce){img{transition:none}}

figcaption{padding-top:14px;column-gap:24px;row-gap:4px;color:var(--rw-muted)}
figcaption>span:first-child{max-width:48em}figcaption a{text-decoration-color:var(--rw-line);transition:text-decoration-color var(--rw-fast)}
figcaption a:hover,figcaption a:focus-visible{text-decoration-color:currentColor}

</style>
