import { livingArticles, livingPhoto, type LivingArticle } from '../../data/living'

// Present one story per category first. Keep catalogue and search data in their original order.
const openers = ['room-to-breathe', 'the-first-hour-home', 'one-lamp-three-scenes']
function order(article: LivingArticle) {
  const lead = openers.indexOf(article.slug)
  if (lead !== -1) return lead
  return openers.length + (article.cover ? 0 : 1)
}
export const journal = [...livingArticles].sort((a, b) => order(a) - order(b))

// Each pairing illustrates a specific paragraph with an existing, credited photograph.
const pairings: Record<string, [sectionIndex: number, photoSlug: string]> = {
  'room-for-everyday': [1, 'room-to-breathe'],
  'a-moment-outside': [0, 'life-by-the-window'],
  'life-by-the-window': [1, 'room-to-breathe'],
  'dinner-for-one': [1, 'life-by-the-window'],
  'furniture-that-moves': [2, 'life-by-the-window'],
  'room-to-breathe': [0, 'the-first-hour-home'],
  'textures-and-colour': [1, 'beauty-on-a-budget'],
  'the-first-hour-home': [2, 'one-lamp-three-scenes'],
  'beauty-on-a-budget': [1, 'textures-and-colour'],
  'one-lamp-three-scenes': [1, 'beauty-on-a-budget'],
  'storage-in-plain-sight': [1, 'the-first-hour-home'],
}

export function illustration(slug: string) {
  const pairing = pairings[slug]
  if (!pairing) return
  const [index, source] = pairing
  const photo = journal.find(item => item.slug === source)?.cover
  if (photo) return { index, photo }
}

export function moreInCategory(article: LivingArticle) {
  const inline = pairings[article.slug]?.[1]
  return journal.filter(item => item.category === article.category &&
    item.slug !== article.slug && item.slug !== inline && livingPhoto(item)).slice(0, 2)
}
