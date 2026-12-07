import {onBeforeUnmount} from 'vue'
import {useRoute, useRouter} from 'vue-router'

// Keep public directory filters for browser Back/Forward within this tab.
// Only an opaque ID goes into history. Search text stays in memory and is discarded on reload.
const entries = new Map<string, {keyword: string; category: string}>()
const documentId = Date.now().toString(36)
let sequence = 0

export function useReadingFilters(snapshot: () => {keyword: string; category: string}) {
  const history = useRouter().options.history
  const location = useRoute().fullPath
  const stored = history.state.rwDirectory
  // A key from a prior document has no in-memory entry after reload.
  const key = typeof stored === 'string' && entries.has(stored) ? stored : documentId + '-' + (++sequence)
  if (key !== stored) history.replace(location, {rwDirectory: key})
  const saved = entries.get(key)
  onBeforeUnmount(() => {
    entries.delete(key)
    entries.set(key, snapshot())
    if (entries.size > 32) entries.delete(entries.keys().next().value!)
  })
  return saved
}
