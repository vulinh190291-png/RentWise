<script setup lang="ts">
import {vReveal} from '../../directives/reveal'
import {computed,ref} from 'vue'
import {RouterLink} from 'vue-router'
import {useReadingFilters} from '../../router/readingFilters'
import {livingArticles,livingCategories,livingPhoto,type LivingCategory} from '../../data/living'
import EditorialPhoto from '../../components/home/EditorialPhoto.vue'
import './living.css'
const category=ref<LivingCategory|'全部'>('全部')
const saved=useReadingFilters(()=>({keyword:'',category:category.value}))
category.value=livingCategories.find(c=>c===saved?.category)??'全部'
const articles=computed(()=>livingArticles.filter(a=>category.value==='全部'||a.category===category.value))
const featured=computed(()=>livingArticles.find(a=>a.featured)!)
const photo=computed(()=>livingPhoto(featured.value))
</script>
<template><main class="living-page">
<header><p class="kicker">LIVING / A JOURNAL OF EVERYDAY LIFE</p><h1>让居住，回到生活本身。</h1><p class="deck">观察空间，记录日常，重新认识身边的物件。</p></header>
<section v-reveal class="living-feature" aria-label="精选专题"><EditorialPhoto variant="feature" v-if="photo" v-bind="photo" priority/><div><p class="kicker">本期精选 / {{featured.category}}</p><h2><RouterLink :to="'/living/'+featured.slug">{{featured.title}} ↗</RouterLink></h2><p>{{featured.deck}}</p><small>{{featured.updated}}</small></div></section>
<section v-reveal class="living-directory" aria-labelledby="directory-title"><h2 id="directory-title">慢慢读，慢慢发现。</h2><div class="living-filters" role="group" aria-label="专题分类"><button v-for="item in ['全部',...livingCategories] as const" :key="item" :aria-pressed="category===item" @click="category=item">{{item}}</button></div><p role="status">{{category}} · {{articles.length}} 篇专题</p><Transition name="rw-content" mode="out-in"><div :key="category"><article v-for="(article,index) in articles" :key="article.slug" class="living-row"><span class="kicker">0{{index+1}} / {{article.category}}</span><div><h3><RouterLink :to="'/living/'+article.slug">{{article.title}} ↗</RouterLink></h3><p>{{article.deck}}</p></div><small>{{article.author}}<br>{{article.updated}}</small></article></div></Transition><p v-if="!articles.length">该分类暂无专题，请选择其他分类。</p></section><aside class="module-note">RentWise 原创专题。没有房源、商品购买或个性化推荐服务。<RouterLink to="/">返回首页</RouterLink></aside></main></template>
