<script setup lang="ts">
import {onMounted,onBeforeUnmount,ref} from 'vue'
import {RouterLink} from 'vue-router'
import type {ReadingLink} from '../../data/crossBusiness'
import type {HousingStory} from '../../data/housingShowcase'
import EditorialPhoto from '../home/EditorialPhoto.vue'
withDefaults(defineProps<{items:ReadingLink[];title?:string;photo?:HousingStory}>(),{title:'继续阅读，把线索连起来。'})
const root=ref<HTMLElement>(),visible=ref(true)
let observer:IntersectionObserver|undefined,media:MediaQueryList|undefined
function reveal(){visible.value=true;observer?.disconnect()}
onMounted(()=>{
 media=matchMedia('(prefers-reduced-motion: reduce)')
 if(root.value && !media.matches && 'IntersectionObserver' in window){visible.value=false;observer=new IntersectionObserver(entries=>{if(entries.some(e=>e.isIntersecting))reveal()},{threshold:.05});observer.observe(root.value)}
 media.addEventListener('change',reveal)
})
onBeforeUnmount(()=>{observer?.disconnect();media?.removeEventListener('change',reveal)})
</script>
<template><section v-if="items.length" ref="root" class="related-reading" :class="{'related-visible':visible,'related-feature':photo}" @focusin="reveal">
 <div v-if="photo" class="related-photo"><EditorialPhoto :src="photo!.image" :alt="photo!.alt" :width="photo!.imageWidth" :height="photo!.imageHeight" :author="photo!.photographer" :source="photo!.source" license="Unsplash License" license-url="https://unsplash.com/license" note="居住空间参考摄影 · 非城市实景或房源"/></div>
 <div class="related-copy"><p class="related-kicker">A NEXT CHAPTER</p><h2>{{title}}</h2><ul><li v-for="item in items" :key="item.key"><span class="related-kicker">{{item.label}}</span><h3><RouterLink :to="item.to">{{item.title}} <span aria-hidden="true">↗</span></RouterLink></h3><p>{{item.reason}}</p></li></ul></div>
</section></template>
<style scoped>
.related-reading{border-top:1px solid var(--rw-line);margin-top:40px;padding:32px 0;opacity:0;transform:translateY(10px);transition:opacity var(--rw-slow),transform var(--rw-slow);color:var(--rw-ink);min-width:0}.related-visible{opacity:1;transform:none}.related-feature{display:grid;grid-template-columns:1.15fr 1fr;gap:64px;align-items:center;margin-top:56px;padding:48px 0}.related-kicker{font-size:11px!important;line-height:1.8;letter-spacing:.1em;color:var(--rw-muted)}.related-reading h2{font-size:clamp(24px,2.3vw,34px);line-height:1.5;font-weight:500;margin:12px 0 24px}.related-reading ul{list-style:none;padding:0;margin:0}.related-reading li{padding:20px 0;border-bottom:1px solid var(--rw-line)}.related-reading li:last-child{border-bottom:0}.related-reading h3{font-size:20px;font-weight:500;line-height:1.6;margin:6px 0}.related-reading a{color:inherit;text-underline-offset:6px;display:inline-block;padding:6px 0;min-height:44px;overflow-wrap:anywhere}.related-reading p{font-size:14px;line-height:1.9;margin:8px 0;color:var(--rw-muted)}.related-photo{min-width:0}.related-photo :deep(img){transition:opacity var(--rw-fast)}@media(hover:hover){.related-photo:hover :deep(img){opacity:.94}}@media(max-width:767px){.related-feature{display:flex;flex-direction:column;align-items:stretch;gap:28px;padding:32px 0}.related-reading{margin-top:28px}.related-reading h3{font-size:19px}}@media(prefers-reduced-motion:reduce){.related-reading{opacity:1;transform:none;transition:none}.related-photo :deep(img){transition:none}}
</style>
