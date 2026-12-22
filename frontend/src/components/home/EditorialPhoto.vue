<script setup lang="ts">
import {ref,watch,onMounted,onBeforeUnmount} from 'vue'
const props = defineProps<{
  src: string
  alt: string
  width: number
  height: number
  author: string
  source: string
  license: string
  licenseUrl: string
  note: string
  description?: string
  priority?: boolean
  variant?: 'feature' | 'preview' | 'article' | 'banner'
}>()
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
<template>
  <figure ref="frame" class="editorial-photo" :class="variant ? `photo-${variant}` : undefined"
    :style="{ '--photo-ratio': width + ' / ' + height }">
    <div class="photo-frame">
      <img v-if="!failed" :src="ready ? src : undefined" :aria-busy="!ready" :alt="alt"
        :width="width" :height="height" :loading="priority ? 'eager' : 'lazy'"
        :fetchpriority="priority ? 'high' : 'auto'" @error="failed = true">
      <div v-else class="fallback" role="status">摄影暂时无法加载，文字内容仍可阅读。</div>
    </div>
    <figcaption>
      <slot name="label" />
      <p v-if="description" class="photo-description">{{ description }}</p>
      <details class="photo-credit">
        <summary :aria-label="`摄影来源与许可：${author}，${license}`">{{ author }} · {{ license }}</summary>
        <div class="credit-details">
          <a :href="source" :aria-label="`作品原页：${author}（新窗口）`" target="_blank" rel="noopener noreferrer">作品原页 ↗</a>
          <a :href="licenseUrl" :aria-label="`许可条款：${license}（新窗口）`" target="_blank" rel="noopener noreferrer">许可条款 ↗</a>
          <p>{{ note }}</p>
        </div>
      </details>
    </figcaption>
  </figure>
</template>

<style scoped>
.editorial-photo{margin:0;min-width:0}
.photo-frame{aspect-ratio:var(--photo-ratio);min-width:0}
.photo-frame img,.fallback{display:block;width:100%;height:100%}
.photo-frame img{object-fit:contain;transition:opacity var(--rw-fast)}
.photo-frame img[aria-busy=true]{visibility:hidden}
.fallback{display:grid;place-items:center;padding:var(--rw-space-2);background:var(--rw-sand);font-size:14px;text-align:center}
.photo-preview{max-width:480px}
.photo-preview .photo-frame{aspect-ratio:4 / 3}
.photo-feature{max-width:720px}
.photo-article{max-width:900px}
.photo-banner .photo-frame{aspect-ratio:2.2;max-height:210px;overflow:hidden;border-radius:var(--rw-radius);background:var(--rw-sand)}
.photo-banner img{object-fit:cover}
figcaption{padding-top:var(--rw-space-1);color:var(--rw-muted);font-size:13px;line-height:1.65;overflow-wrap:anywhere}
.photo-description{margin:0;max-width:48ch}
.photo-credit summary{display:list-item;width:fit-content;max-width:100%;box-sizing:border-box;cursor:pointer;padding-block:6px}
.credit-details{display:flex;flex-wrap:wrap;column-gap:var(--rw-space-2);align-items:center;margin-top:2px}
.credit-details a{color:inherit;text-underline-offset:3px;padding-block:6px}
.credit-details p{flex-basis:100%;margin:0}
.photo-credit summary:focus-visible,.credit-details a:focus-visible{outline:2px solid var(--rw-focus);outline-offset:2px}
@media(max-width:767px){
  .photo-banner .photo-frame{aspect-ratio:2;max-height:180px}
  .photo-credit summary,.credit-details a{min-height:44px;padding-block:11px}
}
@media(hover:hover){.photo-frame:hover img{opacity:.94}}
@media(prefers-reduced-motion:reduce){.photo-frame img{transition:none}}
</style>
