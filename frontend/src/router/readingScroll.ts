import type {Router,RouterScrollBehavior} from 'vue-router'
const names=new Set(['home','explore','city-story','living','living-article','compare','dashboard','content-search'])
const positions=new Map<string,{left:number;top:number}>()
let generation=0
export const readingScroll:RouterScrollBehavior=async(to,from,saved)=>{
 const current=++generation
 if(!names.has(String(to.name)))return false
 if(to.path===from.path&&!saved)return false
 // A fresh directory visit starts at its controls. Only Back/Forward has a saved position.
 const directory = to.name==='content-search'||to.name==='living'
 const position=saved??(directory?undefined:positions.get(to.fullPath))
 if(!position)return {left:0,top:0}
 // Wait for async content to supply the height; never override subsequent user scrolling.
 return new Promise(resolve=>{
  let frame=0,done=false
  const started=performance.now()
  const stop=()=>finish(false)
  function finish(value:typeof position|false){if(done)return;done=true;cancelAnimationFrame(frame);window.removeEventListener('wheel',stop);window.removeEventListener('touchstart',stop);window.removeEventListener('keydown',stop);resolve(value)}
  window.addEventListener('wheel',stop,{once:true,passive:true});window.addEventListener('touchstart',stop,{once:true,passive:true});window.addEventListener('keydown',stop,{once:true})
  function tick(){
   if(current!==generation){finish(false);return}
   const enough=document.documentElement.scrollHeight-window.innerHeight>=position!.top
   // Living reserves its photo frames up front. Offscreen previews may stay lazy indefinitely.
   const busy=document.querySelector('[aria-busy="true"]:not(.living-page .photo-preview img)')
   if((enough&&!busy)||performance.now()-started>4000){finish(position);return}
   frame=requestAnimationFrame(tick)
  }
  frame=requestAnimationFrame(tick)
 })
}
export function rememberReadingScroll(router:Router){
 router.beforeEach((_to,from)=>{if(names.has(String(from.name))){positions.set(from.fullPath,{left:window.scrollX,top:window.scrollY});if(positions.size>40)positions.delete(positions.keys().next().value!)}})
}
