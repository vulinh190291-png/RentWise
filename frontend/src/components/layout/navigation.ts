export const publicNavigation = [
  {label: 'Explore', to: '/explore'},
  {label: 'Living', to: '/living'},
  {label: 'Compare', to: '/compare'},
  {label: 'Learn', to: '/dashboard'},
]
export function isSectionActive(path: string, target: string) {
  return target === '/dashboard'
    ? ['/dashboard', '/diagnosis', '/training', '/assessment', '/results'].includes(path)
    : path === target || path.startsWith(target + '/')
}
