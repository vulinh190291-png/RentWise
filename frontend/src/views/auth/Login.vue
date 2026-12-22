
<script setup lang="ts">
import {ElButton,ElForm,ElFormItem,ElInput} from 'element-plus'
import 'element-plus/es/components/button/style/css'
import 'element-plus/es/components/form/style/css'
import 'element-plus/es/components/form-item/style/css'
import 'element-plus/es/components/input/style/css'
import 'element-plus/es/components/message/style/css'

import { computed, ref } from 'vue'
import {safeReturnTarget} from '../../router/returnTarget'
import { useRouter, useRoute, RouterLink } from 'vue-router'
import { ElMessage, type FormInstance, type FormRules } from 'element-plus'
import EditorialPhoto from '../../components/home/EditorialPhoto.vue'
import {housingStories} from '../../data/housingShowcase'
import '../../styles/learning.css'
import { isAxiosError } from 'axios'
import { User, Lock } from '@element-plus/icons-vue'
import { useAuthStore } from '../../stores/auth'

const photo = computed(() => housingStories.find(item => item.id === 'apartment')!)
const router = useRouter()
const route = useRoute()
const returnTarget = computed(() => safeReturnTarget(route.query.redirect, router))
const authStore = useAuthStore()

const submitting = ref(false)
const loginError = ref('')
const formRef = ref<FormInstance>()

const form = ref({
  username: '',
  password: '',
})

const rules: FormRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
  ],
}

async function handleLogin() {
  if (!formRef.value || submitting.value) return
  submitting.value = true
  loginError.value = ''

  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) { submitting.value = false; return }

  try {
    await authStore.login({
      username: form.value.username,
      password: form.value.password,
    })

    ElMessage.success('登录成功，欢迎回来！')
    await router.replace(returnTarget.value)
  } catch (error) {
    const message =
        isAxiosError(error) && typeof error.response?.data?.message === 'string'
          ? error.response.data.message
          : error instanceof Error ? error.message : '登录失败，请检查账号密码'
    loginError.value = message
  } finally {
    submitting.value = false
  }
}
</script>

<template>
<div class="rw-auth learning-experience login-experience">
 <a class="site-skip" href="#login-form">跳至登录表单</a>
 <main class="rw-container login-split learning-enter">
  <section class="login-editorial">
    <p class="learning-kicker">MY RENTWISE / YOUR OWN PACE</p>
    <h1>让每一次选择，<br>更有自己的把握。</h1>
    <p class="learn-guide">租房合同学习指南 · 押金、维修与退租</p>
    <EditorialPhoto variant="feature" :src="photo.image" :alt="photo.alt" :width="photo.imageWidth" :height="photo.imageHeight" :author="photo.photographer" :source="photo.source" license="Unsplash License" license-url="https://unsplash.com/license" note="居住空间参考摄影 · 非可租房源" priority/>
    <p class="login-note">从读懂一条租约开始，慢慢建立自己的居住判断。</p>
  </section>
  <section id="login-form" class="login-side" tabindex="-1" aria-labelledby="login-title"><p class="learning-kicker">WELCOME BACK</p><h2 id="login-title">欢迎回来。</h2><p class="login-note">登录 My RentWise，继续你的学习旅程。</p>
     <el-form ref="formRef" :model="form" :rules="rules" label-position="top" :disabled="submitting" @submit.prevent="handleLogin">
      <el-form-item label="用户名" prop="username"><el-input id="username" v-model="form.username" autocomplete="username" placeholder="输入用户名" size="large" :prefix-icon="User" /></el-form-item>
      <el-form-item label="密码" prop="password"><el-input id="password" v-model="form.password" type="password" autocomplete="current-password" placeholder="输入密码" size="large" show-password :prefix-icon="Lock" /></el-form-item>
      <p v-if="loginError" class="login-error" role="alert">{{ loginError }}</p>
      <el-button type="primary" native-type="submit" class="login-button" :loading="submitting" :disabled="submitting">{{ submitting ? '正在登录' : '登录，继续学习' }}<span v-if="!submitting" aria-hidden="true">↗</span></el-button>
     </el-form>
     <p class="register-link">第一次来到这里？ <RouterLink :to="{path:'/register',query:{redirect:returnTarget}}">创建账户</RouterLink></p>
  </section>
 </main>
</div>
</template>
<style scoped>
.login-split{display:grid;grid-template-columns:1.15fr 1fr;gap:clamp(40px,7vw,112px);padding-block:56px 72px;align-items:center}.login-editorial h1{font-size:clamp(32px,3.5vw,50px);line-height:1.35;font-weight:500;letter-spacing:-.04em;margin:20px 0 32px}.login-side{padding:36px;max-width:480px;width:100%;background:var(--rw-surface);border:1px solid var(--rw-line);border-radius:24px}.login-side h2{font-size:34px;font-weight:500;margin:16px 0}.login-note{color:var(--rw-muted);font-size:14px;line-height:1.9;margin:20px 0 28px}.login-button{width:100%;justify-content:space-between}.login-error{color:#9b3333;font-size:14px;line-height:1.8}.register-link{font-size:14px;line-height:1.9;margin:24px 0 0}.register-link a{display:inline-flex;min-height:44px;align-items:center}@media(max-width:767px){.login-split{display:flex;flex-direction:column-reverse;gap:40px;padding-block:28px 40px}.login-side{padding:24px}.login-editorial{width:100%}.login-editorial h1{font-size:30px}}

.login-split{padding-block:40px 56px}.login-editorial h1{margin:16px 0 12px;text-wrap:balance}
.learn-guide{margin:0 0 24px;color:var(--rw-muted);font-size:clamp(14px,1.2vw,16px);line-height:1.65;letter-spacing:.04em}
.login-side{box-shadow:var(--rw-shadow)}.login-side h2{letter-spacing:-.03em}
.login-editorial .login-note{max-width:34em;margin:16px 0 0}
@media(min-width:768px){.login-editorial :deep(.photo-frame){max-width:604px}}
@media(max-width:767px){.login-split{padding-block:28px 40px}.login-editorial h1{line-height:1.5}.login-side{box-shadow:none}}

</style>
