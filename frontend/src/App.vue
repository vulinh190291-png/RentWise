<script setup lang="ts">
import {computed} from 'vue'
import {useRoute} from 'vue-router'
import PublicLayout from './components/layout/PublicLayout.vue'
const route = useRoute()
const publicLayout = computed(() => ['home','explore','city-story','living','living-article','compare','login','register','dashboard','content-search'].includes(String(route.name)))
</script>
<template><PublicLayout v-if="publicLayout"><RouterView/></PublicLayout><RouterView v-else/></template>
