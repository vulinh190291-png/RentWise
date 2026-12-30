<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import EditorialPhoto from '../../components/home/EditorialPhoto.vue'
import { livingPhoto, type LivingArticle } from '../../data/living'

const props = defineProps<{ article: LivingArticle; compact?: boolean }>()
const photo = computed(() => {
  const cover = livingPhoto(props.article)
  if (!cover || !props.article.imageId) return cover
  return { ...cover, note: '空间参考摄影。预览按 4:3 取景，阅读页保留原始画幅。' }
})
</script>

<template>
  <article class="living-row">
    <div class="teaser-lead">
      <h3><RouterLink :to="'/living/' + article.slug">{{ article.title }} <span>↗</span></RouterLink></h3>
      <EditorialPhoto v-if="photo" variant="preview" v-bind="photo">
        <template #label><span class="kicker">{{ article.category }}</span></template>
      </EditorialPhoto>
      <div v-else class="teaser-note">
        <blockquote>{{ article.tips[0] }}</blockquote>
        <p class="kicker">{{ article.category }} · 编辑手记</p>
      </div>
    </div>
    <p v-if="!compact" class="teaser-deck">{{ article.deck }}</p>
  </article>
</template>
