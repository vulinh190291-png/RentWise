import type {ObjectDirective} from 'vue'

// Progressive enhancement: content stays readable if motion or observers are unavailable.
const cleanups=new WeakMap<HTMLElement,()=>void>()
export const vReveal:ObjectDirective<HTMLElement,number|undefined>={
 mounted(el,{value}){
  const media=window.matchMedia('(prefers-reduced-motion: reduce)')
  el.dataset.reveal='visible'
  if(media.matches || !('IntersectionObserver' in window))return
  let observer:IntersectionObserver|undefined
  const clear=()=>{
   observer?.disconnect()
   el.removeEventListener('focusin',show)
   media.removeEventListener('change',show)
  }
  function show(){el.dataset.reveal='visible';clear()}
  // Never hide a focused control or delay content when returning to a reading position.
  if(el.contains(document.activeElement))return
  el.style.setProperty('--reveal-delay',`${Math.min(Math.max(value??0,0),3)*45}ms`)
  observer=new IntersectionObserver(entries=>{
   if(entries.some(entry=>entry.isIntersecting))show()
  },{threshold:0,rootMargin:'0px 0px -16px 0px'})
  el.dataset.reveal='pending'
  el.addEventListener('focusin',show)
  media.addEventListener('change',show)
  observer.observe(el)
  cleanups.set(el,clear)
 },
 beforeUnmount(el){cleanups.get(el)?.();cleanups.delete(el)},
}
