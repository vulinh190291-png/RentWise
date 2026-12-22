<script setup lang="ts">
import { RouterLink } from 'vue-router'
import { vReveal } from '../../directives/reveal'
import { cityStories } from '../../data/cityStories'
import { homeStoryCovers } from '../../data/homeStoryCovers'
import { housingStories } from '../../data/housingShowcase'
import { windowFeature } from '../../data/windowFeature'
import { compareCityPhotos } from '../../data/compareCityPhotos'
import EditorialPhoto from '../../components/home/EditorialPhoto.vue'

const featuredStories = cityStories.flatMap(story => {
  const cover = homeStoryCovers.get(story.id)
  return cover ? [{ story, cover }] : []
})
function spacePhoto(id: string) {
  const item = housingStories.find(story => story.id === id)!
  return {
    src: item.image, alt: item.alt, width: item.imageWidth, height: item.imageHeight,
    author: item.photographer, source: item.source, license: 'Unsplash License',
    licenseUrl: 'https://unsplash.com/license', note: '居住空间参考摄影，非房源。'
  }
}
const courtyard = spacePhoto('courtyard')
const apartment = spacePhoto('apartment')
const skyline = { ...compareCityPhotos.get('shanghai')!, description: undefined }
</script>

<template>
  <div class="home">
    <main id="home-main" tabindex="-1" class="shell">
      <section class="hero" aria-labelledby="hero-title">
        <div class="hero-copy">
          <p class="eyebrow">A journal of places &amp; everyday life</p>
          <h1 id="hero-title">读懂居住，<br>也读懂选择。</h1>
          <p class="intro">从街巷走进房间，找找喜欢的生活。<br>比较两座城，也学会看懂一份租约。</p>
          <div class="actions">
            <RouterLink class="primary" to="/explore">探索城市 <span aria-hidden="true">↗</span></RouterLink>
            <RouterLink class="text-link" to="/dashboard">开始风险学习 →</RouterLink>
          </div>
        </div>
        <EditorialPhoto class="hero-photo" variant="feature" v-bind="courtyard" priority>
          <template #label><span>法国乡间 · 树荫下的前院</span></template>
        </EditorialPhoto>
      </section>

      <section id="explore" class="chapter" aria-labelledby="explore-heading">
        <div v-reveal class="section-top">
          <div>
            <p class="eyebrow">01 / Explore</p>
            <h2 id="explore-heading">每一座城，都有自己的生活方式。</h2>
          </div>
          <RouterLink class="text-link" to="/explore">探索全部八座城市 ↗</RouterLink>
        </div>
        <div class="city-editorial">
          <article v-for="({ story, cover }, i) in featuredStories" :key="story.id" v-reveal="i" class="city">
            <EditorialPhoto variant="preview" v-bind="cover">
              <template #label><span>{{ story.city }}</span></template>
            </EditorialPhoto>
            <h3><RouterLink class="photo-link" :to="'/explore/stories/' + story.id">{{ story.title }} <span aria-hidden="true">↗</span></RouterLink></h3>
            <p class="deck">{{ story.deck }}</p>
          </article>
        </div>
      </section>

      <section id="living" v-reveal class="chapter living" aria-labelledby="living-heading">
        <EditorialPhoto variant="feature" v-bind="windowFeature.cover" />
        <div class="living-copy">
          <p class="eyebrow">02 / Living</p>
          <h2 id="living-heading">{{ windowFeature.title }}。</h2>
          <p class="deck">{{ windowFeature.deck }}</p>
          <div class="actions">
            <RouterLink class="primary" :to="'/living/' + windowFeature.slug">阅读本篇 <span aria-hidden="true">↗</span></RouterLink>
            <RouterLink class="text-link" to="/living">全部居住灵感 ↗</RouterLink>
          </div>
        </div>
      </section>

      <section id="tools" class="chapter" aria-labelledby="tools-heading">
        <div v-reveal class="section-top">
          <div>
            <p class="eyebrow">03 / Compare &amp; Learn</p>
            <h2 id="tools-heading">从喜欢的城市，到住下来的决定。</h2>
          </div>
        </div>
        <div class="tools">
          <article v-reveal>
            <EditorialPhoto variant="preview" v-bind="skyline">
              <template #label><span>Compare · 城市比较</span></template>
            </EditorialPhoto>
            <h3>换一座城，一天会怎么过？</h3>
            <p class="deck">沿江的风景、上班的路、每月的开销。选两座城市，看看生活里的差别，再用自己的收入和支出算一份预算。</p>
            <RouterLink class="text-link photo-link" to="/compare">打开城市生活图鉴 ↗</RouterLink>
          </article>
          <article v-reveal="1" class="learn">
            <EditorialPhoto variant="preview" v-bind="apartment">
              <template #label><span>Learn · 租房学习</span></template>
            </EditorialPhoto>
            <h3>搬进去以后，谁来修厨房的水管？</h3>
            <p class="deck">从一次租房风险诊断开始，练习核对押金、维修与退租约定。回看答题记录，把没问清楚的事带到签约前。</p>
            <RouterLink class="text-link photo-link" to="/dashboard">开始风险学习 ↗</RouterLink>
            <small>需登录 · 仅供学习</small>
          </article>
        </div>
      </section>
    </main>
  </div>
</template>

<style scoped>
.home { color: var(--rw-ink); }
h1, h2, h3, p { margin: 0; }
.home :is(h1, h2, h3) { font-weight: 500; letter-spacing: -.035em; line-height: 1.4; text-wrap: balance; }
.home a { color: inherit; text-underline-offset: 5px; }
.hero, .living {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1.38fr);
  gap: clamp(36px, 5vw, 76px);
  align-items: center;
}
.hero { padding: clamp(36px, 4vw, 60px) 0 clamp(32px, 3.6vw, 56px); }
.hero-copy { padding-bottom: 36px; }
.eyebrow {
  display: flex;
  align-items: center;
  gap: 14px;
  text-transform: uppercase;
  color: var(--rw-muted);
  font-size: 12px;
  line-height: 1.7;
  letter-spacing: .15em;
}
.eyebrow::before { content: ''; width: 32px; height: 1px; background: currentColor; }
.hero h1 { font-size: clamp(46px, 5vw, 72px); line-height: 1.22; letter-spacing: -.055em; margin: 26px 0; }
.intro, .deck { color: var(--rw-muted); font-size: 16px; line-height: 1.9; }
.intro, .living .deck { font-size: 17px; }
.actions { display: flex; align-items: center; gap: 16px 28px; flex-wrap: wrap; margin-top: 32px; }
.primary, .text-link { display: inline-flex; align-items: center; min-height: 44px; font-size: 15px; }
.home .primary { min-height: 50px; padding: 12px 24px; gap: 28px; color: white; border-radius: 99px; text-decoration: none; }
.home .primary:hover { background: #454540; }
.primary span { font-size: 18px; }
.chapter { border-top: 1px solid var(--rw-line); padding-block: var(--rw-section-space); }
.section-top { display: flex; gap: 16px; justify-content: space-between; align-items: end; margin-bottom: 36px; }
.section-top .text-link { flex-shrink: 0; }
h2 { font-size: clamp(28px, 2.6vw, 38px); margin-top: 14px; }
.city-editorial, .tools { display: grid; gap: clamp(24px, 3vw, 44px); grid-template-columns: repeat(3, minmax(0, 1fr)); }
.city, .tools article { position: relative; min-width: 0; }
.home :deep(figcaption) { display: flex; align-items: baseline; flex-wrap: wrap; gap: 0 8px; }
.home :deep(figcaption > span) { margin-right: auto; color: var(--rw-ink); font-size: 14px; }
.home :deep(.photo-credit) { position: relative; z-index: 2; max-width: 100%; }
.home :deep(.credit-details a) { display: inline-block; }
h3 { font-size: clamp(21px, 1.65vw, 25px); margin: 12px 0; }
.city h3 a { text-decoration: none; }
.city h3 span { font-size: .75em; }
.photo-link::after { content: ''; position: absolute; inset: 0; z-index: 1; }
.photo-link:focus-visible::after { outline: 2px solid var(--rw-focus); outline-offset: 4px; }
.city :deep(.photo-frame), .tools :deep(.photo-frame) { overflow: hidden; background: var(--rw-sand); }
.city :deep(img), .tools :deep(img) { transition: transform var(--rw-slow) var(--rw-ease); }
@media (hover: hover) {
  article:has(.photo-link:hover) :deep(img) { transform: scale(1.025); }
  .city h3 a:hover { text-decoration: underline; }
}
.living { grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr); gap: clamp(36px, 8vw, 120px); }
.living h2 { font-size: clamp(32px, 3.2vw, 47px); margin: 24px 0; }
.living .deck { max-width: 25em; }
.tools { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.tools .photo-preview { max-width: none; }
.tools :deep(.photo-frame) { aspect-ratio: 16 / 9; }
.tools :deep(img) { object-fit: cover; object-position: var(--city-position, center); }
.tools h3 { font-size: clamp(22px, 2vw, 29px); }
.tools .deck { max-width: 34em; }
.tools .text-link { margin-top: 12px; }
.tools small { font-size: 13px; margin-left: 18px; color: var(--rw-muted); }
@media (max-width: 1100px) {
  .intro, .living .deck, .deck { font-size: 15px; }
  .hero { grid-template-columns: 1fr 1.16fr; }
  .actions { gap: 10px 16px; }
  .home .primary { gap: 14px; padding-inline: 18px; }
  .city :deep(figcaption) { display: block; }
  .city :deep(figcaption > span) { display: block; margin: 4px 0; }
}
@media (max-width: 767px) {
  .hero, .living, .city-editorial, .tools { grid-template-columns: minmax(0, 1fr); gap: 28px; }
  .hero-copy { padding: 0; }
  .hero h1 { font-size: clamp(38px, 11vw, 50px); margin: 20px 0; }
  .eyebrow { font-size: 11px; gap: 10px; }
  .eyebrow::before { width: 24px; }
  .section-top { display: block; margin-bottom: 22px; }
  h2 { font-size: 26px; }
  .intro { max-width: 25em; }
  .actions { margin-top: 20px; }
  .home .primary, .text-link { font-size: 14px; }
  .city .photo-preview { max-width: none; }
  .city :deep(figcaption) { display: flex; }
  h3 { margin-top: 8px; }
  .living-copy { grid-row: 1; }
  .living h2 { margin: 14px 0; }
  .living .deck { max-width: none; }
  .tools small { display: inline-block; margin-left: 10px; }
}
</style>
