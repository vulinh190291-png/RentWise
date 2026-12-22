import { homeStoryCovers } from './homeStoryCovers'
import { landscapes } from './compareLandscapes'

type Inset = {
  src: string
  width: number
  height: number
  alt: string
  description: string
  author: string
  source: string
  license: string
  licenseUrl: string
  note: string
}

// Each pair follows the reading order. The original cover is maintained in cityStories.
export const storyIllustrations = new Map<string, [Inset, Inset]>([
  ['beijing', [
    {
      src: '/images/story-insets/beijing-yinzha.jpg', width: 960, height: 627,
      alt: '北京银闸胡同入口的树木、沿街铺面与巷道', description: '五四大街望向银闸胡同，树荫下的街巷逐渐收窄。',
      author: 'Daniel Case', source: 'https://commons.wikimedia.org/wiki/File:Yinzha_Hutong,_Beijing,_from_Wusi_Street.jpg',
      license: 'CC BY-SA 3.0', licenseUrl: 'https://creativecommons.org/licenses/by-sa/3.0/',
      note: '《Yinzha Hutong, Beijing, from Wusi Street》。Wikimedia Commons 等比缩略图，保留原幅与原色。'
    },
    {
      src: '/images/story-insets/beijing-courtyard.jpg', width: 960, height: 720,
      alt: '北京一处院内的树木、屋檐和院中人影', description: '北京胡同里的一处院落，阳光穿过枝叶落在院中。',
      author: 'Tonkie', source: 'https://commons.wikimedia.org/wiki/File:Peking_Hutong_courtyard.JPG',
      license: 'CC BY-SA 3.0', licenseUrl: 'https://creativecommons.org/licenses/by-sa/3.0/',
      note: '《Peking Hutong courtyard》。Wikimedia Commons 等比缩略图，保留原幅与原色。'
    },
  ]],
  ['shanghai', [
    { ...homeStoryCovers.get('shanghai')!, description: '上海步高里，沿街的拱门通向里弄。' },
    {
      src: '/images/story-insets/shanghai-siming.jpg', width: 960, height: 638,
      alt: '上海四明村支弄内相对的砖墙和晾晒的衣物', description: '四明村的一条支弄，晾晒的衣物伸向巷道。',
      author: 'Livelikerw', source: 'https://commons.wikimedia.org/wiki/File:A_Sub-Lane_in_Siming_Cun_Shanghai.JPG',
      license: 'CC BY-SA 3.0', licenseUrl: 'https://creativecommons.org/licenses/by-sa/3.0/',
      note: '《A Sub-Lane in Siming Cun Shanghai》。Wikimedia Commons 等比缩略图，保留原幅与原色。'
    },
  ]],
  ['suzhou', [
    {
      src: '/images/story-insets/suzhou-pingjiang.jpg', width: 960, height: 720,
      alt: '苏州平江路临水的白墙、木窗与茶座', description: '平江路历史街区，窗与茶座朝向河道。',
      author: 'Leiem', source: 'https://commons.wikimedia.org/wiki/File:Pingjiang_Rd_Area_(4).jpg',
      license: 'CC BY-SA 4.0', licenseUrl: 'https://creativecommons.org/licenses/by-sa/4.0/',
      note: '《Pingjiang Rd Area (4)》。Wikimedia Commons 等比缩略图，保留原幅与原色。'
    },
    {
      src: '/images/story-insets/suzhou-garden.jpg', width: 960, height: 639,
      alt: '苏州网师园中临水的亭廊和倒影', description: '网师园的池水与亭廊，展示私家园林的造景。',
      author: 'xiquinhosilva', source: 'https://commons.wikimedia.org/wiki/File:Master_of_the_Nets_Garden_Suzhou.jpg',
      license: 'CC BY 2.0', licenseUrl: 'https://creativecommons.org/licenses/by/2.0/',
      note: '《Master of the Nets Garden Suzhou》。Wikimedia Commons 等比缩略图，保留原幅与原色。'
    },
  ]],
  ['guangzhou', [
    {
      src: '/images/story-insets/guangzhou-arcade.jpg', width: 960, height: 720,
      alt: '广州恩宁路骑楼的廊柱、檐口与楼上窗户', description: '从恩宁路的廊下抬头看，柱列上方是成排的窗。',
      author: '古海岸遗址', source: 'https://commons.wikimedia.org/wiki/File:Guangzhou_Liwan_Enning_Lu_20220726.105304.jpg',
      license: 'CC BY-SA 4.0', licenseUrl: 'https://creativecommons.org/licenses/by-sa/4.0/',
      note: '《Guangzhou Liwan Enning Lu 20220726.105304》。Wikimedia Commons 等比缩略图，保留原幅与原色。'
    },
    {
      src: '/images/story-insets/guangzhou-street.jpg', width: 960, height: 720,
      alt: '雨后广州恩宁路两侧的建筑和街上的自行车', description: '退到街对面，可以看清恩宁路沿街连续的檐线。',
      author: 'Tombus20032000', source: 'https://commons.wikimedia.org/wiki/File:Enning_Lu_2026.jpg',
      license: 'CC BY-SA 4.0', licenseUrl: 'https://creativecommons.org/licenses/by-sa/4.0/',
      note: '《Enning Lu 2026》。Wikimedia Commons 等比缩略图，保留原幅与原色。'
    },
  ]],
  ['xiamen', [
    { ...landscapes.get('xiamen')!, description: '鼓浪屿的暮色，海面另一侧是城市的灯火。', note: '《Gulangyu at dusk》，2019 年。Wikimedia Commons 等比缩略图，保留原幅与原色。' },
    {
      src: '/images/story-insets/xiamen-veranda.jpg', width: 500, height: 334,
      alt: '厦门鼓浪屿汇丰银行公馆旧址外的台阶与廊柱', description: '鼓浪屿汇丰银行公馆旧址，另取一例观察台阶与外廊。',
      author: 'Siyuwj', source: 'https://commons.wikimedia.org/wiki/File:Former_Residence_of_HSBC_Bank,_Kulangsu,_2019-09-26_01.jpg',
      license: 'CC BY-SA 4.0', licenseUrl: 'https://creativecommons.org/licenses/by-sa/4.0/',
      note: '《Former Residence of HSBC Bank, Kulangsu, 2019-09-26 01》。Wikimedia Commons 等比缩略图，保留原幅与原色。'
    },
  ]],
  ['lijiang', [
    {
      src: '/images/story-insets/lijiang-canal.jpg', width: 500, height: 375,
      alt: '丽江古城水渠旁的石岸、灯笼和店面', description: '大研古城，街巷沿着水渠展开。',
      author: '© BrokenSphere / Wikimedia Commons', source: 'https://commons.wikimedia.org/wiki/File:Old_Town_of_Lijiang_canal_2.JPG',
      license: 'CC BY-SA 3.0', licenseUrl: 'https://creativecommons.org/licenses/by-sa/3.0/',
      note: '《Old Town of Lijiang canal 2》。Wikimedia Commons 等比缩略图，保留原幅与原色。'
    },
    {
      src: '/images/story-insets/lijiang-yard.jpg', width: 500, height: 334,
      alt: '丽江院子里摆放的竹篓、陶罐和木凳', description: '丽江一处院落里的日常器物，具体院名未注明。',
      author: 'Rod Waddington', source: 'https://commons.wikimedia.org/wiki/File:Courtyard_in_Lijiang_(44760743451).jpg',
      license: 'CC BY-SA 2.0', licenseUrl: 'https://creativecommons.org/licenses/by-sa/2.0/',
      note: '《Courtyard in Lijiang (44760743451)》。Wikimedia Commons 等比缩略图，保留原幅与原色。'
    },
  ]],
  ['huangshan', [
    {
      src: '/images/story-insets/huangshan-lane.jpg', width: 500, height: 375,
      alt: '安徽西递沿巷的白墙、门楼与木窗', description: '西递，临巷的门楼和木窗。',
      author: 'EditQ', source: 'https://commons.wikimedia.org/wiki/File:Xidi,_Anhui_6.jpg',
      license: 'CC BY-SA 4.0', licenseUrl: 'https://creativecommons.org/licenses/by-sa/4.0/',
      note: '《Xidi, Anhui 6》。Wikimedia Commons 等比缩略图，保留原幅与原色。'
    },
    {
      src: '/images/story-insets/huangshan-court.jpg', width: 500, height: 358,
      alt: '西递民居天井内的木构楼层和院心', description: '西递一处天井，具体宅名未核实。',
      author: 'EditQ', source: 'https://commons.wikimedia.org/wiki/File:Xidi,_Anhui_22.jpg',
      license: 'CC BY-SA 4.0', licenseUrl: 'https://creativecommons.org/licenses/by-sa/4.0/',
      note: '《Xidi, Anhui 22》。Wikimedia Commons 等比缩略图，保留原幅与原色。'
    },
  ]],
  ['harbin', [
    {
      src: '/images/story-insets/harbin-street.jpg', width: 500, height: 332,
      alt: '哈尔滨松光电影院沿街立面和积雪', description: '道外北三道街的松光电影院，作为冬日街景参照。',
      author: 'Johan Bilien', source: 'https://commons.wikimedia.org/wiki/File:%E5%93%88%E5%B0%94%E6%BB%A8%E9%81%93%E5%A4%96%E5%8C%97%E4%B8%89%E9%81%93%E8%A1%97%E6%9D%BE%E5%85%89%E7%94%B5%E5%BD%B1%E9%99%A2_20091217.jpg',
      license: 'CC BY-SA 2.0', licenseUrl: 'https://creativecommons.org/licenses/by-sa/2.0/',
      note: '《哈尔滨道外北三道街松光电影院 20091217》。Wikimedia Commons 等比缩略图，保留原幅与原色。'
    },
    {
      src: '/images/story-insets/harbin-wing.jpg', width: 960, height: 720,
      alt: '哈尔滨呼兰萧红故居厢房外观与木格窗', description: '呼兰萧红故居的厢房，照片可见木窗与屋檐。',
      author: '牵玉的绳', source: 'https://commons.wikimedia.org/wiki/File:%E8%90%A7%E7%BA%A2%E6%95%85%E5%B1%85%E5%86%85%E7%9A%84%E5%8E%A2%E6%88%BF.JPG',
      license: 'CC BY-SA 3.0', licenseUrl: 'https://creativecommons.org/licenses/by-sa/3.0/',
      note: '《萧红故居内的厢房》。Wikimedia Commons 等比缩略图，保留原幅与原色。'
    },
  ]],
])
