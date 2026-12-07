export interface CitySource { title: string; url: string; checkedAt: string }
export interface ExploreCity {
  id: string; name: string; pinyin: string; tag: string
  geography: string; climate: string; culture: string
  housingTitle: string; housing: string; risk: string
  updatedAt: string; sources: CitySource[]
}
const isObject = (v: unknown): v is Record<string, unknown> => typeof v === 'object' && v !== null
const nonempty = (v: unknown): v is string => typeof v === 'string' && v.trim().length > 0
const fields = ['id','name','pinyin','tag','geography','climate','culture','housingTitle','housing','risk','updatedAt'] as const
function isCity(value: unknown): value is ExploreCity {
  if (!isObject(value) || !fields.every(key => nonempty(value[key]))) return false
  return /^[a-z-]+$/.test(String(value.id)) && Array.isArray(value.sources) && value.sources.length > 0 && value.sources.every(source =>
    isObject(source) && nonempty(source.title) && nonempty(source.checkedAt) && nonempty(source.url) && /^https:\/\//.test(source.url))
}
export function parseCityDirectory(data: unknown): ExploreCity[] {
  if (!isObject(data) || data.version !== '0.1' || !Array.isArray(data.cities)) throw new Error('explore-cities.json 资料格式或版本无效')
  const ids = new Set<string>()
  const cities = data.cities.map((city, i) => {
    if (!isCity(city)) throw new Error(`explore-cities.json cities[${i}] 字段、标识或来源无效`)
    if (ids.has(city.id)) throw new Error(`explore-cities.json cities[${i}] 重复标识 ${city.id}`)
    ids.add(city.id)
    return city
  })
  return cities
}
// Static, versioned editorial data only; reset by a full reload, never cache failures.
let cachedCities: ExploreCity[] | undefined
export async function loadCities(signal: AbortSignal): Promise<ExploreCity[]> {
  signal.throwIfAborted()
  if (cachedCities) return structuredClone(cachedCities)
  const response = await fetch(`${import.meta.env.BASE_URL}data/explore-cities.json`, { signal })
  if (!response.ok) throw new Error('城市资料请求失败')
  const cities = parseCityDirectory(await response.json())
  signal.throwIfAborted()
  cachedCities = structuredClone(cities)
  return cities
}
export function matchesCity(city: ExploreCity, query: string): boolean {
  const key = query.trim().toLocaleLowerCase()
  return [city.name, city.pinyin, city.tag, city.housingTitle].some(text => text.toLocaleLowerCase().includes(key))
}
