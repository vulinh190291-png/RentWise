export interface CompareCity { slug: string; name: string }

export async function compareCities(signal: AbortSignal): Promise<CompareCity[]> {
  const response = await fetch('/api/content/cities', { signal })
  if (!response.ok) throw new Error('城市目录暂时无法读取')
  const data: unknown = await response.json()
  if (!Array.isArray(data) || !data.every(city => city && typeof city.name === 'string' &&
      typeof city.slug === 'string' && /^[a-z-]+$/.test(city.slug)) ||
      new Set(data.map(city => city.slug)).size !== data.length) {
    throw new Error('城市目录格式无效')
  }
  return data
}
