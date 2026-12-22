<script setup lang="ts">
import { computed } from 'vue'
import ArticleActions from '../workspace/ArticleActions.vue'
import SourceList from '../content/SourceList.vue'
import EditorialPhoto from '../home/EditorialPhoto.vue'
import { vReveal } from '../../directives/reveal'
import type { CityStory } from '../../data/cityStories'
import { storyIllustrations } from '../../data/storyIllustrations'

const props = defineProps<{ story: CityStory }>()
// Keep the opening phrase together when a title needs two lines.
const titleParts = computed(() => {
  const { title } = props.story
  const lead = ['在街道与屋檐', '海风吹过的', '山水之间的', '白墙黛瓦下的', '当居住遇见']
    .find(phrase => title.startsWith(phrase))
  const split = lead?.length ?? title.indexOf('，') + 1
  return split ? [title.slice(0, split), title.slice(split)] : [title]
})
const spreads = computed(() => {
  const { id, sections } = props.story
  const photos = storyIllustrations.get(id)
  // Group short, single-paragraph chapters in pairs. Longer chapters stand alone.
  const step = sections.every(section => 'text' in section) ? 2 : 1
  const rows = []
  for (let start = 0; start < sections.length; start += step) {
    rows.push({
      photo: photos?.[rows.length],
      chapters: sections.slice(start, start + step).map((section, offset) => ({
        number: String(start + offset + 1).padStart(2, '0'),
        title: section.title,
        paragraphs: 'paragraphs' in section ? section.paragraphs : [section]
      }))
    })
  }
  return rows
})
</script>

<template>
  <article class="story">
    <div class="opening" :class="{ portrait: story.image && story.image.height > story.image.width }">
      <header>
        <p class="eyebrow">{{ story.city }} · 居住文化笔记</p>
        <h1 tabindex="-1" id="story-title" :aria-label="story.title"><span v-for="part in titleParts" :key="part">{{ part }}</span></h1>
        <p class="deck">{{ story.deck }}</p>
        <ArticleActions type="story" :content-id="story.id" />
      </header>
      <EditorialPhoto v-if="story.image" class="story-cover" variant="article" priority
        :src="story.image.src" :alt="story.image.alt" :width="story.image.width" :height="story.image.height"
        :author="story.image.author" :source="story.image.work" :license="story.image.license"
        :license-url="story.image.licenseUrl" :description="story.image.caption" :note="story.image.changes" />
      <div v-else class="photo-pending" role="status">城市摄影待补充</div>
    </div>

    <div class="reading">
      <div v-for="(spread, i) in spreads" :key="spread.chapters[0].title" v-reveal
        class="spread" :class="{ reverse: i % 2, 'text-only': !spread.photo }">
        <div class="copy">
          <section v-for="chapter in spread.chapters" :key="chapter.title">
            <h2><span aria-hidden="true">{{ chapter.number }}</span>{{ chapter.title }}</h2>
            <div class="passage">
              <p v-for="(paragraph, index) in chapter.paragraphs" :key="index">
                {{ paragraph.text }}
                <a v-if="paragraph.source >= 0" class="reference" target="_blank" rel="noopener noreferrer"
                  :href="story.sources[paragraph.source].url" :title="story.sources[paragraph.source].title"
                  :aria-label="`资料 ${paragraph.source + 1}，${story.sources[paragraph.source].title}（新窗口）`"
                >资料 {{ paragraph.source + 1 }} ↗</a>
              </p>
            </div>
          </section>
        </div>
        <EditorialPhoto v-if="spread.photo" class="inset" variant="article" v-bind="spread.photo" />
      </div>

      <aside v-if="story.observations?.length">
        <div>
          <h2>带着问题，观察居所</h2>
          <p>以下为 RentWise 编辑建议，非房屋检测、风险统计或法律意见。</p>
        </div>
        <ul><li v-for="item in story.observations" :key="item">{{ item }}</li></ul>
      </aside>
      <section class="story-sources">
        <div>
          <h2>资料来源与阅读边界</h2>
          <p>{{ story.status === 'Approved' ? '已审定' : '编辑初稿' }} · 核验日期 {{ story.updated }}</p>
          <p>核验日期与原文发布日期分开记录。历史样本不代表全城居民，本文不提供房价、租金或房源。</p>
        </div>
        <SourceList :sources="story.sources" ordered suffix="（新窗口）" />
      </section>
    </div>
  </article>
</template>

<style scoped>
.story {
  --column-gap: clamp(32px, 5vw, 78px);
  --row-gap: clamp(32px, 3.4vw, 54px);
  --detail: #526958;
}
h1, h2, p, ul { margin: 0; }
.opening, .spread, .text-only section, aside, .story-sources {
  display: grid;
  gap: var(--column-gap);
  align-items: center;
}
.opening {
  grid-template-columns: minmax(0, .9fr) minmax(0, 1.1fr);
  padding-block: 20px var(--row-gap);
}
.portrait {
  max-width: 994px;
  margin: auto;
  grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr);
}
.portrait .story-cover { width: 100%; max-width: 355px; justify-self: center; }
.eyebrow { display: flex; align-items: center; gap: 14px; color: var(--detail); font-size: 14px; letter-spacing: .11em; }
.eyebrow::before { content: ''; width: 38px; height: 1px; background: currentColor; }
h1 { margin: 20px 0; font-size: clamp(36px, 4vw, 56px); line-height: 1.24; font-weight: 550; letter-spacing: -.035em; text-wrap: balance; }
h1 span { display: inline-block; max-width: 100%; }
.deck { font-size: clamp(16px, 1.32vw, 18px); line-height: 1.9; color: #55534d; }
header :deep(.article-actions) { margin-top: 24px; }
.photo-pending { display: grid; place-items: center; aspect-ratio: 4/3; background: var(--rw-sand); }
.story :deep(figcaption) { display: flex; gap: 0 16px; align-items: baseline; flex-wrap: wrap; line-height: 1.7; }
.story :deep(.photo-description) { max-width: none; }
.story :deep(.photo-credit[open]) { flex-basis: 100%; }
.spread {
  grid-template-columns: minmax(0, .85fr) minmax(0, 1fr);
  padding-block: var(--row-gap);
  border-top: 1px solid var(--rw-line);
}
.inset { grid-area: 1 / 1; width: 100%; max-width: 480px; justify-self: center; }
.reverse { grid-template-columns: minmax(0, 1fr) minmax(0, .85fr); }
.reverse .inset { grid-column: 2; }
.text-only { display: block; }
h2 { font-size: clamp(22px, 2vw, 28px); font-weight: 550; line-height: 1.45; letter-spacing: -.02em; text-wrap: pretty; }
.copy h2 { display: flex; align-items: baseline; gap: 14px; }
.copy h2 span { color: var(--detail); font-size: 14px; font-weight: 500; letter-spacing: .07em; }
.copy section + section { margin-top: 28px; }
.passage { margin-top: 12px; }
.passage p, li { font-size: 17px; line-height: 1.9; }
.passage p + p { margin-top: 12px; }
.reference { display: inline-block; font-size: 13px; color: var(--detail); text-decoration: none; white-space: nowrap; }
.reference:hover { text-decoration: underline; text-underline-offset: 4px; }
.story :deep(a:focus-visible) { outline: 2px solid var(--rw-focus); outline-offset: 3px; }
.text-only section, aside, .story-sources { grid-template-columns: minmax(0, 1fr) minmax(0, 1.8fr); align-items: start; }
.text-only .passage { margin: 0; }
aside { background: #eeefe8; padding: clamp(24px, 3vw, 44px); align-items: center; }
aside h2, .story-sources h2 { font-size: 22px; }
aside p, .story-sources p { font-size: 14px; line-height: 1.8; color: var(--rw-muted); margin-top: 8px; }
aside ul { padding-left: 1.2em; }
aside li { font-size: 16px; }
aside li::marker, .story-sources :deep(li::marker) { color: var(--detail); }
aside li + li { margin-top: 6px; }
.story-sources { padding-block: var(--row-gap); border-top: 1px solid var(--rw-line); }
aside + .story-sources { border: none; }
.story-sources :deep(ol) { margin: 0; padding-left: 1.45em; }
.story-sources :deep(li) { padding-left: 4px; line-height: 1.85; font-size: 15px; }
.story-sources :deep(li + li) { margin-top: 10px; }
.story-sources :deep(a) { color: inherit; text-decoration-color: #acaea5; text-underline-offset: 5px; overflow-wrap: anywhere; }
@media (max-width: 960px) {
  .passage p { font-size: 16px; }
  .copy h2 { gap: 9px; }
}
@media (max-width: 767px) {
  .opening, .spread, .text-only section, aside, .story-sources { display: flex; flex-direction: column; align-items: stretch; gap: 20px; }
  .opening { padding-block: 16px 22px; }
  .eyebrow { font-size: 13px; gap: 10px; }
  h1 { margin: 14px 0; font-size: clamp(30px, 8.8vw, 40px); line-height: 1.32; }
  header :deep(.article-actions) { margin-top: 16px; }
  .portrait .story-cover { max-width: 390px; }
  .portrait .story-cover, .spread .inset { margin: auto; }
  .spread { padding-block: 26px 18px; }
  .copy h2 { font-size: clamp(19px, 6vw, 22px); text-wrap: balance; }
  .copy section + section { margin-top: 22px; }
  .text-only { padding-bottom: 28px; }
  .text-only section { gap: 12px; }
  .reference { line-height: 34px; min-width: 52px; text-align: center; }
  aside { padding: 20px; gap: 12px; }
  .story-sources :deep(a) { display: inline-block; padding-block: 6px; vertical-align: top; }
  .story-sources :deep(li + li) { margin-top: 2px; }
}
</style>
