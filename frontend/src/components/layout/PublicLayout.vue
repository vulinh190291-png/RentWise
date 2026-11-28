<script setup lang="ts">
import SiteHeader from './SiteHeader.vue'
import SiteFooter from './SiteFooter.vue'
import '../../styles/public-layout.css'
</script>
<template><div class="public-layout"><a class="site-skip" href="#public-content">跳至正文</a><SiteHeader/><div id="public-content" tabindex="-1"><slot/></div><SiteFooter/></div></template>
