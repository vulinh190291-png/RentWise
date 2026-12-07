<script setup lang="ts">
import {computed, nextTick, onMounted, onBeforeUnmount, ref, watch} from 'vue'
import {RouterLink, useRoute, useRouter} from 'vue-router'
import {useAuthStore} from '../../stores/auth'
import {publicNavigation, isSectionActive} from './navigation'
import {safeReturnTarget} from '../../router/returnTarget'
const route = useRoute(), router = useRouter(), auth = useAuthStore()
const open = ref(false), toggle = ref<HTMLButtonElement>(), panel = ref<HTMLElement>()
const returnTarget = computed(() => safeReturnTarget(['login','register'].includes(String(route.name)) ? route.query.redirect : route.fullPath, router))
const loginLink = computed(() => ({path: '/login', query: {redirect: returnTarget.value}}))
async function close(restore = false) { open.value = false; if (restore) { await nextTick(); toggle.value?.focus() } }
watch(() => route.fullPath, () => close())
function focusOut(event: FocusEvent) {
  // Chromium can blur a hidden desktop link or menu toggle before the media callback.
  if (!wasMobile && viewport?.matches && event.relatedTarget === null && panel.value?.contains(event.target as Node)) focusHiddenByResize = true
  if (wasMobile && !viewport?.matches && event.relatedTarget === null && event.target === toggle.value) toggleHiddenByResize = true
  if (open.value && !panel.value?.contains(event.relatedTarget as Node) && event.relatedTarget !== toggle.value) void close()
}
let viewport: MediaQueryList | undefined
let wasMobile = false, focusHiddenByResize = false, toggleHiddenByResize = false
async function viewportChanged() {
  const active = document.activeElement
  const wasToggle = active === toggle.value || toggleHiddenByResize
  const wasPanel = (!!active && !!panel.value?.contains(active)) || focusHiddenByResize
  focusHiddenByResize = false
  toggleHiddenByResize = false
  wasMobile = !!viewport?.matches
  await close()
  await nextTick()
  if (viewport?.matches && wasPanel) toggle.value?.focus()
  else if (!viewport?.matches && wasToggle) panel.value?.querySelector<HTMLElement>('a')?.focus()
}
onMounted(() => { viewport = matchMedia('(max-width:767px)'); wasMobile = viewport.matches; viewport.addEventListener('change', viewportChanged) })
onBeforeUnmount(() => viewport?.removeEventListener('change', viewportChanged))
async function logout() {
  auth.logout()
  await close()
  if (route.meta.requiresAuth) await router.replace('/')
}
</script>
<template>
<header class="site-header site-container" @keydown.esc.prevent="open && close(true)" @focusout="focusOut">
 <RouterLink class="site-brand" to="/">RentWise<span>居住有知，选择有底。</span></RouterLink>
 <button ref="toggle" class="site-menu-toggle site-button" aria-controls="site-menu" :aria-expanded="open" @click="open = !open">{{open ? '关闭菜单' : '菜单'}}</button>
 <div id="site-menu" ref="panel" class="site-menu" :class="{'is-open':open}">
  <nav aria-label="主导航"><RouterLink v-for="item in publicNavigation" :key="item.to" :to="item.to" :aria-current="isSectionActive(route.path,item.to) ? 'page' : undefined">{{item.label}}</RouterLink></nav>
  <div class="site-account"><RouterLink to="/search">知识检索</RouterLink><template v-if="auth.isAuthenticated"><RouterLink to="/dashboard">我的学习</RouterLink><button class="site-button" @click="logout">退出登录</button></template><template v-else><RouterLink :to="loginLink" :aria-current="route.name==='login' ? 'page' : undefined">登录</RouterLink><RouterLink :to="{path:'/register',query:loginLink.query}">注册 ↗</RouterLink></template></div>
 </div>
</header>
</template>
