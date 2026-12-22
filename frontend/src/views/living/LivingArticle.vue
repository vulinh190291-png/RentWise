<script setup lang="ts">
import { computed, ref, watch, nextTick } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import ArticleActions from '../../components/workspace/ArticleActions.vue'
import SourceList from '../../components/content/SourceList.vue'
import RelatedReading from '../../components/content/RelatedReading.vue'
import EditorialPhoto from '../../components/home/EditorialPhoto.vue'
import { vReveal } from '../../directives/reveal'
import { livingArticles, livingPhoto } from '../../data/living'
import { citiesForLiving, learningForLiving } from '../../data/crossBusiness'
import { illustration, moreInCategory } from './journal'
import LivingTeaser from './LivingTeaser.vue'
import './living.css'

const route = useRoute()
const article = computed(() => livingArticles.find(a => a.slug === route.params.slug))
const cover = computed(() => article.value && livingPhoto(article.value))
const inset = computed(() => article.value && illustration(article.value.slug))
const more = computed(() => article.value ? moreInCategory(article.value) : [])
const title = ref<HTMLElement>()
watch(() => route.params.slug, async () => {
  await nextTick()
  title.value?.focus({ preventScroll: true })
})
</script>

<template>
  <main class="living-page living-article">
    <nav aria-label="专题导航">
      <RouterLink to="/living">← 返回 Living 目录</RouterLink>
      <RouterLink to="/">首页</RouterLink>
    </nav>

    <template v-if="article">
      <header class="article-heading">
        <p class="journal-label">Living / {{ article.category }}</p>
        <h1 ref="title" tabindex="-1">{{ article.title }}</h1>
        <p class="deck">{{ article.deck }}</p>
        <p class="byline">{{ article.author }} · 更新 <time :datetime="article.updated">{{ article.updated }}</time></p>
        <ArticleActions :key="article.slug" type="living" :content-id="article.slug" />
      </header>
      <EditorialPhoto v-if="cover" :key="article.slug" variant="article" v-bind="cover" priority />
      <div v-else class="living-placeholder">
        <blockquote>{{ article.tips[0] }}</blockquote>
        <small>编辑手记 · 专题摄影待补充</small>
      </div>

      <div :key="'reading-' + article.slug" class="living-reading">
        <section v-for="(section, i) in article.sections" :key="section.title"
          v-reveal class="reading-section" :class="{ illustrated: inset?.index === i }">
          <div>
            <h2>{{ section.title }}</h2>
            <p>{{ section.text }}</p>
          </div>
          <EditorialPhoto v-if="inset && inset.index === i" variant="preview" v-bind="inset.photo" />
        </section>

        <section class="living-tips">
          <h2>可以从这些小事开始</h2>
          <ul><li v-for="tip in article.tips" :key="tip">{{ tip }}</li></ul>
        </section>

        <section class="living-sources">
          <h2>署名、来源与阅读边界</h2>
          <p>本文由 {{ article.author }} 撰写，为原创编辑建议，不是专业检测、效果保证或商品测评。</p>
          <SourceList :sources="article.sources" />
        </section>
      </div>

      <RelatedReading :key="article.slug" :items="[...citiesForLiving(article.slug), ...learningForLiving(article.slug)]"
        title="沿着这个问题，继续阅读。" />
      <footer class="living-more">
        <div class="journal-heading">
          <h2>继续读 · {{ article.category }}</h2>
          <RouterLink to="/living">浏览全部专题 <span aria-hidden="true">→</span></RouterLink>
        </div>
        <div class="living-grid">
          <LivingTeaser v-for="other in more" :key="other.slug" :article="other" compact />
        </div>
      </footer>
    </template>
    <section v-else class="living-empty">
      <h1>专题尚未发布</h1>
      <p>此地址没有对应文章，请返回目录选择已有专题。</p>
    </section>
  </main>
</template>
