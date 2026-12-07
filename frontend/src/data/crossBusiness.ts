import type {RouteLocationRaw} from 'vue-router'
import {cityStories} from './cityStories'
import {livingArticles} from './living'
export interface ReadingLink {key:string; label:string; title:string; reason:string; to:RouteLocationRaw}
// Editorial thematic connections, not claims about a city's contemporary housing.
// Evidence: cityStories sections/observations and living article sections/tips.
export const editorialConnections = [
 {city:'beijing',article:'a-moment-outside',reason:'从院落中的室内外关系，延伸到日常户外空间的观察与使用边界。'},
 {city:'shanghai',article:'room-for-everyday',reason:'从里弄的居住空间组织，延伸到自己房间里的日常动线观察。'},
 {city:'suzhou',article:'a-moment-outside',reason:'从宅园与水乡的阅读，延伸到户外空间观察；历史园林不等同普通住宅。'},
]
export const cityLocation = (city:string):RouteLocationRaw => ({path:'/explore',query:{city}})
export const compareLocation = (city:string):RouteLocationRaw => ({path:'/compare',query:{left:city}})
export function livingForCity(city:string):ReadingLink[] {
 return editorialConnections.filter(c=>c.city===city).flatMap(c=>{
  const article=livingArticles.find(a=>a.slug===c.article)
  return article?[{key:c.article,label:'LIVING / 延伸阅读',title:article.title,reason:c.reason,to:'/living/'+article.slug}]:[]
 })
}
export function citiesForLiving(slug:string):ReadingLink[] {
 return editorialConnections.filter(c=>c.article===slug).flatMap(c=>{
  const story=cityStories.find(s=>s.id===c.city)
  return story?[{key:c.city,label:'EXPLORE / '+story.city,title:story.title,reason:c.reason,to:'/explore/stories/'+story.id}]:[]
 })
}
export function learningForLiving(slug:string):ReadingLink[] {
 const reasons:Record<string,string>={
  'room-for-everyday':'专题提醒租住空间的改动先与房东确认。进一步练习识别合同中的维修与责任约定。',
  'a-moment-outside':'专题涉及共享空间的使用边界与维护责任。通过租约练习，学习提出更明确的问题。',
 }
 return reasons[slug]?[{key:'learn',label:'LEARN / 实用知识',title:'把观察带进租约阅读',reason:reasons[slug],to:'/dashboard'}]:[]
}
export const learningFromCompare:ReadingLink[]=[{key:'learn',label:'LEARN / 租房风险学习',title:'看过城市，再读懂具体的租约',reason:'城市概况不能代替合同核对。从初始诊断开始，练习识别费用、维修与违约责任。',to:'/dashboard'}]
