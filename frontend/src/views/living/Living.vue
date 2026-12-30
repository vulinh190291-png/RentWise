<script setup lang="ts">
import { computed, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { vReveal } from '../../directives/reveal'
import { useReadingFilters } from '../../router/readingFilters'
import { livingCategories, livingPhoto, type LivingCategory } from '../../data/living'
import EditorialPhoto from '../../components/home/EditorialPhoto.vue'
import LivingTeaser from './LivingTeaser.vue'
import { journal } from './journal'
import './living.css'

const category = ref<LivingCategory | '全部'>('全部')
const saved = useReadingFilters(() => ({ keyword: '', category: category.value }))
category.value = livingCategories.find(c => c === saved?.category) ?? '全部'
const filters = ['全部', ...livingCategories] as const
const articles = computed(() => journal.filter(a => category.value === '全部' || a.category === category.value))
const featured = journal.find(a => a.featured)!
const photo = livingPhoto(featured)
</script>

<template>
  <main class="living-page living-journal">
    <header class="journal-masthead">
      <div>
        <p class="journal-label">Living Journal</p>
        <h1>让居住，回到生活本身。</h1>
      </div>
      <p class="deck">观察空间，记录日常，重新认识身边的物件。</p>
    </header>

    <section v-reveal class="living-feature" aria-label="精选专题">
      <EditorialPhoto v-if="photo" variant="feature" v-bind="photo" priority />
      <div class="feature-copy">
        <p class="kicker">本期精选 <span aria-hidden="true">/</span> {{ featured.category }}</p>
        <h2>{{ featured.title }}</h2>
        <p class="deck">{{ featured.deck }}</p>
        <RouterLink :to="'/living/' + featured.slug" :aria-label="'阅读专题：' + featured.title">
          阅读专题 <span aria-hidden="true">→</span>
        </RouterLink>
      </div>
    </section>

    <section class="living-directory" aria-labelledby="directory-title">
      <div class="journal-heading">
        <h2 id="directory-title">慢慢读，慢慢发现。</h2>
        <div class="living-filters" role="group" aria-label="专题分类">
          <button v-for="item in filters" :key="item"
            :aria-pressed="category === item" @click="category = item">{{ item }}</button>
        </div>
        <p role="status">{{ category }} · {{ articles.length }} 篇专题</p>
      </div>
      <Transition name="rw-content" mode="out-in">
        <div v-if="articles.length" :key="category" class="living-grid">
          <LivingTeaser v-for="item in articles" :key="item.slug" :article="item" />
        </div>
        <p v-else>该分类暂无专题，请选择其他分类。</p>
      </Transition>
    </section>
    <aside class="module-note">
      RentWise 原创专题。没有房源、商品购买或个性化推荐服务。
      <RouterLink to="/">返回首页</RouterLink>
    </aside>
  </main>
</template>
