<script setup lang="ts">
import {RouterLink} from 'vue-router'
import {publicNavigation} from './navigation'
</script>
<template><footer class="site-footer site-container"><div><RouterLink class="site-brand" to="/">RentWise</RouterLink><p>看见生活的可能，理解选择的依据。</p></div><nav aria-label="页脚导航"><RouterLink v-for="item in publicNavigation" :key="item.to" :to="item.to">{{item.label}}</RouterLink></nav><p class="site-footer-note">居住文化探索与租房风险教育，不提供房源交易或法律意见。<br>摄影作者与许可随图展示，展开署名可查看出处；历史建筑样本不代表全城住宅。</p></footer></template>
