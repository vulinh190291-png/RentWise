import type {Router} from 'vue-router'

// Accept only explicit, known internal routes. Auth and catch-all routes would loop.
export function safeReturnTarget(value: unknown, router: Router): string {
  if (typeof value !== 'string' || !value.startsWith('/') || value.startsWith('//') || /[\\\s\x00-\x1f]/.test(value)) return '/dashboard'
  try {
    const decoded = decodeURIComponent(value)
    if (decoded.startsWith('//') || /[\\\s\x00-\x1f]/.test(decoded)) return '/dashboard'
    const target = router.resolve(value)
    if (!target.name || ['login', 'register'].includes(String(target.name)) || target.matched.some(record => record.redirect)) return '/dashboard'
    return target.fullPath
  } catch { return '/dashboard' }
}
