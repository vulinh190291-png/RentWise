<script setup lang="ts">
import { computed, nextTick, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import RelatedReading from '../../components/content/RelatedReading.vue'
import { livingForCity, compareLocation, cityLocation } from '../../data/crossBusiness'
import CityStory from '../../components/stories/CityStory.vue'
import { exploreNavigation } from '../../data/exploreNavigation'
import { cityStories } from '../../data/cityStories'

const route = useRoute()
const index = computed(() => cityStories.findIndex(s => s.id === route.params.cityId))
const story = computed(() => cityStories[index.value])
const previous = computed(() => cityStories[index.value - 1])
const next = computed(() => cityStories[index.value + 1])

watch(() => route.params.cityId, async () => {
  await nextTick()
  document.querySelector<HTMLElement>('#story-title')?.focus({ preventScroll: true })
})
</script>

<template>
  <main class="story-page">
    <nav class="top" aria-label="故事导航">
      <RouterLink :to="story ? cityLocation(story.id) : '/explore'">← {{ exploreNavigation.map ? '返回地图与城市目录' : '返回城市目录' }}</RouterLink>
      <span v-if="story">住宅故事 &nbsp; {{ String(index + 1).padStart(2, '0') }} / {{ String(cityStories.length).padStart(2, '0') }}</span>
    </nav>
    <CityStory v-if="story" :key="`story-${story.id}`" :story="story" />
    <section v-else role="status">
      <h1>故事尚未发布</h1>
      <p>请返回城市目录，可继续阅读各城的基础档案。</p>
    </section>
    <RelatedReading v-if="story" :key="story.id" :items="[{
      key: 'compare', label: 'COMPARE / 城市生活图鉴', title: '把' + story.city + '放入城市比较',
      reason: '在来源与口径边界内并列阅读城市资料，不作评分排名。', to: compareLocation(story.id)
    }, ...livingForCity(story.id)]" />
    <nav v-if="story" class="sequence" aria-label="篇章导航">
      <RouterLink v-if="previous" :to="`/explore/stories/${previous.id}`">上一篇 · {{ previous.city }}</RouterLink>
      <RouterLink v-if="next" :to="`/explore/stories/${next.id}`">下一篇 · {{ next.city }}</RouterLink>
      <RouterLink :to="cityLocation(story.id)">返回城市目录</RouterLink>
    </nav>
  </main>
</template>

<style scoped>
.story-page {
  width: min(1160px, calc(100% - var(--rw-gutter) * 2));
  margin: auto;
  padding-block: 12px 40px;
  color: var(--rw-ink);
  min-height: 100vh;
}
.top, .sequence { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 4px 16px; font-size: 14px; }
.top span { color: var(--rw-muted); font-size: 13px; letter-spacing: .06em; font-variant-numeric: tabular-nums; }
.sequence { border-top: 1px solid var(--rw-line); padding-top: 14px; }
a { color: inherit; padding-block: 12px; min-height: 44px; text-decoration: none; }
a:hover { text-decoration: underline; text-underline-offset: 5px; }
a:focus-visible { outline: 2px solid var(--rw-focus); outline-offset: 4px; }
.story-page :deep(.related-reading) { margin: 0; padding-block: 28px; }
.story-page :deep(.related-copy h2) { margin: 4px 0 12px; font-size: 26px; }
.story-page :deep(.related-copy li) { padding-block: 10px; }
.story-page :deep(.related-copy h3) { margin: 0; }
.story-page :deep(.related-copy p) { margin: 0; }
@media (min-width: 768px) {
  .story-page :deep(.related-copy ul) { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px 48px; }
  .story-page :deep(.related-copy li) { border: none; }
}
@media (max-width: 767px) {
  .story-page { padding-block: 4px 28px; }
  .top span { font-size: 12px; letter-spacing: 0; }
  .sequence { font-size: 13px; gap: 2px 10px; }
  .story-page :deep(.related-copy h2) { font-size: 22px; }
}
</style>
