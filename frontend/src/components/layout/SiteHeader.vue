<script setup lang="ts">
import {computed, nextTick, ref, watch} from 'vue'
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
  if (open.value && !panel.value?.contains(event.relatedTarget as Node) && event.relatedTarget !== toggle.value) void close()
}
async function logout() {
  auth.logout()
  await close()
  if (route.meta.requiresAuth) await router.replace('/')
}
</script>
<template>
<header class="site-header site-container" @keydown.esc.prevent="close(true)">
 <RouterLink class="site-brand" to="/">RentWise<span>居住有知，选择有底。</span></RouterLink>
 <button ref="toggle" class="site-menu-toggle site-button" aria-controls="site-menu" :aria-expanded="open" @click="open = !open">{{open ? '关闭菜单' : '菜单'}}</button>
 <div id="site-menu" ref="panel" class="site-menu" :class="{'is-open':open}" @focusout="focusOut">
  <nav aria-label="主导航"><RouterLink v-for="item in publicNavigation" :key="item.to" :to="item.to" :aria-current="isSectionActive(route.path,item.to) ? 'page' : undefined">{{item.label}}</RouterLink></nav>
  <div class="site-account"><template v-if="auth.isAuthenticated"><RouterLink to="/dashboard">我的学习</RouterLink><button class="site-button" @click="logout">退出登录</button></template><template v-else><RouterLink :to="loginLink" :aria-current="route.name==='login' ? 'page' : undefined">登录</RouterLink><RouterLink :to="{path:'/register',query:loginLink.query}">注册 ↗</RouterLink></template></div>
 </div>
</header>
</template>
