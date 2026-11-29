<script setup lang="ts">
import {RouterLink} from 'vue-router'
import '../../styles/learning.css'
withDefaults(defineProps<{focus?:boolean;label?:string}>(),{focus:true,label:'风险学习'})
</script>
<template><div class="learning-experience"><header v-if="focus" class="learning-header"><RouterLink class="learning-brand" to="/dashboard">My RentWise<span>{{label}}</span></RouterLink><RouterLink class="learning-return" to="/dashboard">返回个人空间 ↗</RouterLink></header><div class="learning-enter"><slot/></div></div></template>
