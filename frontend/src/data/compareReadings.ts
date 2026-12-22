// Curated reading accompanies the six API dimensions. It never changes a metric or status.
import { cityStories } from './cityStories'
import { compareCityPhotos } from './compareCityPhotos'

interface Source { title: string; url: string }
interface Reading {
  title: string
  text: string
  tip?: string
  sources: Source[]
}
export const homes = new Map<string, Reading>([
  ['beijing', {
    title: '国贸商圈里的服务式公寓',
    text: '建国门外大街上，国贸公寓和写字楼、商场同处一个街区。从开敞单间到多居室，开放式厨房把做饭和用餐的空间连在一起。',
    tip: '下班时从地铁口走到公寓门厅，看看晚归时哪些出入口还开放。',
    sources: [{title: '中国国际贸易中心 · 国贸公寓', url: 'https://www.cwtc.com/gmgy.html'}],
  }],
  ['shanghai', {
    title: '黄浦江畔的高层公寓',
    text: '从外滩看浦东，第一眼是陆家嘴的天际线。换到浦明路上的滨江凯旋门，临江一侧的视线转向了外滩。隔着同一条江，两岸的窗景各有不同。',
    tip: '到具体楼层看窗外有无遮挡，关窗听一听噪声，再留意高峰时段要等多久的电梯。',
    sources: [{title: '新鸿基地产 · 滨江凯旋门项目介绍', url: 'https://www.shkp.com/zh-CN/our-business/mainland-and-other-properties/shanghai-arch'}],
  }],
  ['guangzhou', {
    title: '海珠街巷里的青年公寓',
    text: '从珠江边的写字楼回到街巷，住房也换了尺度。海珠区北山、仑头的青年社区曾把一批旧出租屋连片改造，为附近上班的年轻人提供住处。',
    tip: '傍晚从公交站走到楼下，留意巷口照明、门禁和沿街店铺的声音。',
    sources: [{title: '南方+ · 海珠青年居住社区', url: 'https://pc.nfnews.com/38/2253783.html'}],
  }],
  ['suzhou', {
    title: '金鸡湖畔的多层住宅',
    text: '湖畔的高楼之间，也有步行尺度的街区。星汉街上的嘉怡苑由多层住宅、商业楼和馨都广场商业街组成，部分单元后来加装了电梯。',
    tip: '走到具体门栋，确认搬家时能否用电梯，再从楼下走一趟日常买菜的路。',
    sources: [{title: '苏州工业园区 · 金鸡湖街道嘉怡苑', url: 'https://www.sipac.gov.cn/szghjswyh/gzdt/202312/e632a7732602486c87cb2be39fd1b981.shtml'}],
  }],
  ['xiamen', {
    title: '公交场站上方的岛内公寓',
    text: '从临海双塔转向岛内东部，观音山公寓把几种日常叠在一起。低层是公交场站和商场，五层留给公共活动，六层往上才是保障性租赁住房。',
    tip: '分别走一遍乘车和回家的路线，在室内关窗听听车流声。',
    sources: [{title: '厦门安居集团 · 观音山公寓', url: 'https://www.xmanju.com/project.php?sub_id=13&type_id=30'}],
  }],
  ['lijiang', {
    title: '古城区里的现代居住小区',
    text: '从古城的瓦顶望向居民区，另一种日常在楼下展开。祥和街道的瑞馨佳园和贴心苑是公租房小区，楼间既有停车的地方，也有人坐下来晒太阳、聊家常。',
    tip: '留意楼间日照，走一遍日常出门的路。申请公租房还要核对当地资格条件。',
    sources: [{title: '丽江融媒 · 古城区公共租赁住房走访', url: 'https://www.lijiang.cn/article/165490.html'}],
  }],
  ['huangshan', {
    title: '新安江南岸的住宅社区',
    text: '在屯溪，江面把两岸的生活联系在一起。阳湖镇柏山社区位于新安江以南，江南新城黄口片区就在这里。住在这侧，桥的位置也会影响日常出行。',
    tip: '如果工作地点在对岸，按上班时段从小区门口实走一遍过桥路线。',
    sources: [{title: '中安在线 · 屯溪区柏山社区', url: 'https://szah.anhuinews.com/xxsz/202011/t20201113_4957445.html'}],
  }],
  ['harbin', {
    title: '群力新城的社区生活',
    text: '从松花江沿岸的楼群看向小区内部，住处和餐桌之间可以只有一段步行距离。群力新城曾在小区内开设业主餐厅和助老餐厅，提供日常简餐。',
    tip: '冬天看房，留意单元门的保温和楼道通风，再确认附近用餐点的开放时间。',
    sources: [{title: '黑龙江省工信厅 · 群力新城社区服务', url: 'https://gxt.hlj.gov.cn/gxt/c107056/202410/c00_31773984.shtml'}],
  }],
])

export const culture = new Map<string, Reading>([
  ['beijing', {
    title: '首都的红色记忆与剧场生活',
    text: '在北大红楼读中国共产党早期北京组织的历史，转进箭杆胡同，寻找《新青年》编辑部旧址。换个周末，去国家大剧院听室内乐，跟着导赏认识一部作品。',
    sources: [
      {title: '北京东城区 · 红色文化路线', url: 'https://www.beijing.gov.cn/ywdt/gqrd/202312/t20231220_3505946.html'},
      {title: '国家大剧院 · 周末音乐会', url: 'https://www.beijing.gov.cn/renwen/sy/whkb/202301/t20230116_2901026.html'},
    ],
  }],
  ['shanghai', {
    title: '外滩的西式建筑与海派日常',
    text: '沿江看穹顶和钟楼，转进九江路，在街角的露天咖啡座坐一会儿。到了 2025 年外滩音乐节，爵士乐和音乐剧又把外滩源的步行街变成了露天舞台。',
    sources: [
      {title: '上海市政府 · 外滩建筑', url: 'https://www.shanghai.gov.cn/citywalk/20260625/9dfb6f86b9664e018607b5cc9ec9a53c.html'},
      {title: '黄浦区 · 九江路咖啡外摆', url: 'https://www.shanghai.gov.cn/nw17239/20250722/e95b0a456e354f86a92db1a49d88e259.html'},
      {title: '解放日报 · 外滩音乐节', url: 'https://www.shanghai.gov.cn/nw4411/20251018/70f842c557a8474385eee6c082ccb587.html'},
    ],
  }],
])

export const culturePhotos = new Map([
  ['beijing', {
    src: '/images/cityscapes/culture-beijing.jpg', width: 1280, height: 853,
    description: '国家大剧院', alt: '北京国家大剧院的银色外壳和玻璃穹顶倒映在水中',
    author: 'Xiquinho Silva', source: 'https://commons.wikimedia.org/wiki/File:National_Centre_for_the_Performing_Arts.jpg',
    license: 'CC BY 2.0', licenseUrl: 'https://creativecommons.org/licenses/by/2.0/',
    note: '《National Centre for the Performing Arts》，2024 年。采用 Wikimedia Commons 等比缩略图，网页横幅取景。摄影 © Xiquinho Silva（xiquinhosilva）。',
    style: { '--city-position': '50% 100%' },
  }],
  ['shanghai', {
    src: '/images/cityscapes/culture-shanghai.jpg', width: 1280, height: 853,
    description: '外滩建筑群', alt: '上海外滩街角，石砌立面的穹顶与海关大楼钟楼并立',
    author: 'Ekrem Canli', source: 'https://commons.wikimedia.org/wiki/File:Bund_Shanghai_2014.jpg',
    license: 'CC BY-SA 3.0', licenseUrl: 'https://creativecommons.org/licenses/by-sa/3.0/',
    note: '《Bund Shanghai 2014》，2014 年。采用 Wikimedia Commons 等比缩略图，网页横幅取景，照片沿用 CC BY-SA 3.0。',
    style: { '--city-position': '50% 12%' },
  }],
])

// Other cities use the existing story introduction, photo and sources together.
export function readingFor(slug: string, dimension: string) {
  if (dimension === 'housing') {
    const note = homes.get(slug)
    return note && { ...note, photo: compareCityPhotos.get(slug) }
  }
  if (dimension !== 'culture') return
  const note = culture.get(slug)
  if (note) return { ...note, photo: culturePhotos.get(slug) }
  const story = cityStories.find(item => item.id === slug)
  if (!story) return
  const image = story.image
  return {
    title: story.title, text: story.deck, tip: undefined, sources: [] as Source[],
    photo: image && {
      src: image.src, width: image.width, height: image.height, alt: image.alt,
      source: image.work, author: image.author, license: image.license, licenseUrl: image.licenseUrl,
      note: image.caption + image.changes + '本页按横幅取景，照片沿用原许可。'
    },
  }
}

export const commuteReport = 'https://huiyan.baidu.com/cms/report/2024annualtrafficreport/百度地图《2024年度中国城市交通报告》.pdf#page=22'
interface Sample { minutes: number; km: number; area: '主城区' | '市辖区' }
// 百度地图《2024年度中国城市交通报告》附件 3. No ranks or personal estimates.
export const commuteSamples = new Map<string, Sample>([
  ['beijing', { minutes: 41.96, km: 12.21, area: '主城区' }],
  ['shanghai', { minutes: 37.17, km: 10.09, area: '主城区' }],
  ['guangzhou', { minutes: 32.20, km: 7.99, area: '主城区' }],
  ['harbin', { minutes: 32.39, km: 9.33, area: '市辖区' }],
  ['xiamen', { minutes: 30.95, km: 6.92, area: '市辖区' }],
  ['suzhou', { minutes: 29.88, km: 6.97, area: '市辖区' }],
])
export const transitExamples = new Map([
  ['lijiang', {
    route: '4 路 · 丽江站至古城口', text: '2023 年公布的上行线路经过玉龙县政府、忠义市场和古城口。',
    title: '丽江网 · 2023 年公交线路', url: 'https://www.lijiang.cn/article/119637.html',
  }],
  ['huangshan', {
    route: '21 路 · 黄山北站至老街', text: '2025 年的乘车指南建议在老街二马路站下车，步行前往屯溪老街。',
    title: '黄山发布 · 2025 年公交指南', url: 'https://www.thepaper.cn/newsDetail_forward_30574432',
  }],
])
