import { cityStories } from './cityStories'
import { livingArticles } from './living'
import type { ExploreCity } from './explore'

export const searchCategories = ['Explore', 'Living', 'Learn'] as const
export type SearchCategory = typeof searchCategories[number]
export interface SearchEntry {
  category: SearchCategory
  title: string
  summary: string
  tags: string[]
  path: string
}

// Editorial introductions only. Do not index learning cases, answers, history or profile data.
const topics = [
  ['押金返还', '退房时如何核对押金的退还条件、交接记录及扣款凭证。', '押金', '交接'],
  ['提前退租', '搬离原定住处前，了解需要核对的通知方式、交接时间和结算约定。', '搬家', '租期'],
  ['维修责任', '设施出现问题时，从合同中找出报修渠道、费用分担与留存记录的办法。', '报修', '设施'],
  ['费用承担', '从水电、物业和其他费用的结算周期开始，梳理账单由谁确认。', '水电', '账单'],
  ['违约责任', '阅读约定中的触发条件、处理流程及责任范围，找到值得进一步询问之处。', '合同', '租约'],
] as const

export function publicIndex(cities: readonly ExploreCity[]): SearchEntry[] {
  return [
    ...cities.map(c => ({category: 'Explore' as const, title: c.name + ' · 城市档案', summary: c.geography,
      tags: [c.name, c.pinyin, c.housingTitle, c.tag], path: '/explore?city=' + c.id})),
    ...cityStories.map(s => ({category: 'Explore' as const, title: s.title, summary: s.deck,
      tags: [s.city, s.id, '居住故事'], path: '/explore/stories/' + s.id})),
    ...livingArticles.map(a => ({category: 'Living' as const, title: a.title, summary: a.deck,
      tags: [a.category, '居住专题'], path: '/living/' + a.slug})),
    ...topics.map(([title, summary, ...tags]) => ({category: 'Learn' as const, title, summary,
      tags: ['租房知识', ...tags], path: '/dashboard'})),
  ]
}
export function searchContent(entries: readonly SearchEntry[], query: string, category: SearchCategory | '全部') {
  const terms = query.trim().normalize('NFKC').toLowerCase().split(/\s+/).filter(Boolean)
  return entries.filter(item => {
    if (category !== '全部' && item.category !== category) return false
    const text = [item.title, item.summary, ...item.tags].join(' ').normalize('NFKC').toLowerCase()
    return terms.every(term => text.includes(term))
  })
}
