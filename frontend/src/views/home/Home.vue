<script setup lang="ts">
import {vReveal} from '../../directives/reveal'
import {computed} from 'vue'
import {RouterLink} from 'vue-router'
import {cityStories} from '../../data/cityStories'
import {housingStories} from '../../data/housingShowcase'
import EditorialPhoto from '../../components/home/EditorialPhoto.vue'
const courtyard=computed(()=>housingStories.find(s=>s.id==='courtyard')!)
const apartment=computed(()=>housingStories.find(s=>s.id==='apartment')!)
</script>
<template>
<div class="home">


 <main id="home-main" tabindex="-1" class="shell">
  <section class="hero" aria-labelledby="hero-title"><div class="hero-copy"><p class="eyebrow">A JOURNAL OF PLACES & EVERYDAY LIFE</p><h1 id="hero-title">读懂居住，<br>也读懂选择。</h1><p class="intro">一座城的街巷，一扇窗里的日常。<br>从看见喜欢的生活，走向更有把握的选择。</p><div class="actions"><RouterLink class="primary" to="/explore">探索城市 <span aria-hidden="true">↗</span></RouterLink><RouterLink class="text-link" to="/dashboard">开始风险学习 →</RouterLink></div><p class="hero-foot">城市文化 · 居住灵感 · 租房风险学习</p></div><EditorialPhoto class="hero-photo" :src="courtyard.image" :alt="courtyard.alt" :width="courtyard.imageWidth" :height="courtyard.imageHeight" :author="courtyard.photographer" :source="courtyard.source" license="Unsplash License" license-url="https://unsplash.com/license" note="空间观察 / 法国乡间住宅，非房源" priority /></section>
  <section id="explore" class="chapter" aria-labelledby="explore-heading"><div v-reveal class="section-top"><div><p class="eyebrow">01 / EXPLORE</p><h2 id="explore-heading">每一座城，都有自己的生活方式。</h2></div><RouterLink class="text-link" to="/explore">探索全部八座城市 ↗</RouterLink></div><p class="section-intro">从一处真实的建筑开始，读街巷、材料与日常之间的联系。</p><div class="city-editorial"><article v-for="(story,i) in cityStories" :key="story.id" v-reveal="i" class="city"><EditorialPhoto v-if="story.image" :src="story.image.src" :alt="story.image.alt" :width="story.image.width" :height="story.image.height" :author="story.image.author" :source="story.image.work" :license="story.image.license" :license-url="story.image.licenseUrl" :note="story.image.changes" /><div class="city-copy"><p class="eyebrow">0{{i+1}} / {{story.city}}</p><h3><RouterLink :to="`/explore/stories/${story.id}`">{{story.title}} <span aria-hidden="true">↗</span></RouterLink></h3><p>{{story.deck}}</p><small>文化内容样本 · Draft · 核验 {{story.updated}}</small></div></article></div></section>
  <section id="living" v-reveal class="chapter living" aria-labelledby="living-heading"><EditorialPhoto :src="apartment.image" :alt="apartment.alt" :width="apartment.imageWidth" :height="apartment.imageHeight" :author="apartment.photographer" :source="apartment.source" license="Unsplash License" license-url="https://unsplash.com/license" note="灵感参考摄影 / 非可租房源" /><div class="living-copy"><p class="eyebrow">02 / LIVING <span class="status">编辑专题</span></p><h2 id="living-heading">给日常，<br>留一点喜欢的空间。</h2><p>从一处光线、一张餐桌，到室内外的连接。从空间、生活方式与日常物件，阅读居住灵感专题。</p><p class="quiet">原创编辑示例，没有商品推荐、交易或房源服务。</p><RouterLink class="text-link" to="/living">阅读 Living 专题 ↗</RouterLink></div></section>
  <section id="tools" class="chapter" aria-labelledby="tools-heading"><div v-reveal class="section-top"><div><p class="eyebrow">03 / TOOLS FOR THOUGHTFUL CHOICES</p><h2 id="tools-heading">喜欢之后，也需要认真想一想。</h2></div></div><div class="tools"><article v-reveal><p class="eyebrow">COMPARE <span class="status">生活图鉴</span></p><h3>让选择，更有条理。</h3><p>从六个生活维度并列阅读城市资料。明确来源与缺失，不做城市评分排名。</p><RouterLink class="text-link" to="/compare">打开城市生活图鉴 ↗</RouterLink></article><article v-reveal="1" class="learn"><p class="eyebrow">LEARN / 已可使用</p><h3>签约之前，先练习识别风险。</h3><p>从初始诊断开始，了解薄弱项，再通过训练与阶段测评，练习辨认租约中值得追问的细节。</p><RouterLink class="primary" to="/dashboard">开始风险学习 <span aria-hidden="true">↗</span></RouterLink><small>需要登录 · 用于教育，不构成法律意见</small></article></div></section>
 </main>

</div>
</template>
<style scoped>
.home{background:var(--rw-bg);color:var(--rw-ink)}.shell{width:min(1280px,calc(100% - 96px));margin:auto}.skip:focus{top:10px}a{color:inherit;text-underline-offset:5px}.hero{display:grid;grid-template-columns:1fr 1.15fr;align-items:center;gap:56px;padding:64px 0 72px}.eyebrow{font-size:10px;letter-spacing:.13em;line-height:1.8;color:#706d65}.hero h1{font-size:clamp(38px,4.5vw,66px);line-height:1.25;font-weight:500;letter-spacing:-.05em;margin:30px 0 24px}.intro{font-size:16px;line-height:2;color:#656159}.actions{display:flex;align-items:center;flex-wrap:wrap;gap:22px;margin:32px 0}.primary{display:inline-flex;align-items:center;justify-content:space-between;gap:28px;background:var(--rw-ink);color:#fff;border-radius:999px;padding:15px 24px;text-decoration:none;font-size:13px;min-height:48px}.primary:hover{background:#47463f}.text-link{font-size:13px;display:inline-block;padding:14px 0}.hero-foot{font-size:10px;color:#79756b;letter-spacing:.12em;margin-top:42px}.chapter{padding:64px 0;border-top:1px solid var(--rw-line);scroll-margin-top:24px}.section-top{display:flex;justify-content:space-between;gap:28px;align-items:end}h2{font-size:clamp(27px,2.5vw,36px);line-height:1.45;font-weight:500;letter-spacing:-.035em;margin:14px 0}h3{font-size:25px;font-weight:500;line-height:1.45;margin:12px 0 18px}.section-intro{font-size:14px;line-height:1.9;color:#706d65;margin-bottom:36px}.city-editorial{display:grid;grid-template-columns:.8fr 1fr 1fr;gap:32px;align-items:start}.city:nth-child(2){padding-top:56px}.city:nth-child(3){padding-top:112px}.city-copy{padding:22px 0}.city h3 a{text-decoration:none}.city h3 span{font-size:17px}.city-copy>p:not(.eyebrow){font-size:13px;line-height:1.95;color:#656159}.city small{font-size:10px;color:#79756b}.living{display:grid;grid-template-columns:1.2fr 1fr;gap:72px;align-items:center}.living-copy>p:not(.eyebrow){font-size:14px;line-height:2;max-width:390px}.living h2{font-size:clamp(30px,3vw,44px)}.status{display:inline-block;border:1px solid #c8c3b8;padding:3px 9px;border-radius:999px;font-size:10px;margin-left:10px;letter-spacing:0}.quiet{color:#79756b;font-size:12px!important}.tools{display:grid;grid-template-columns:1fr 1fr;gap:0;margin-top:32px}.tools article{padding:32px 48px 32px 0}.tools article+article{border-left:1px solid var(--rw-line);padding:32px 0 32px 48px}.tools p:not(.eyebrow){font-size:14px;line-height:2;max-width:450px;color:#656159}.tools .primary{margin:14px 0}.tools small{display:block;font-size:10px;color:#79756b}
@media(max-width:1100px){.shell{width:calc(100% - 64px)}.hero{gap:32px}.city-editorial{gap:24px}.living{gap:36px}.hero h1{font-size:44px}}
@media(max-width:767px){.shell{width:calc(100% - 40px)}.hero{display:flex;flex-direction:column;align-items:stretch;padding:36px 0 40px;gap:28px}.hero h1{font-size:42px;margin:22px 0}.intro{font-size:14px}.actions{gap:20px;margin:24px 0}.hero-foot{margin:24px 0 0}.chapter{padding:40px 0}.section-top{display:block}.city-editorial{display:block}.city:nth-child(n){padding:0 0 24px}.city-copy{padding:18px 0}.living{display:flex;flex-direction:column-reverse;gap:24px}.living h2{font-size:32px}.tools{display:block;margin-top:16px}.tools article,.tools article+article{padding:24px 0;border-left:0}.tools article+article{border-top:1px solid var(--rw-line)}.eyebrow{font-size:9px}.primary{padding:14px 20px}.hero-photo{width:100%}}
/* Keep the three mobile previews compact without cropping licensed architecture photography. */
@media(max-width:767px){
 .city :deep(figure img),.city :deep(figure .fallback){aspect-ratio:4 / 3;object-fit:contain}
}

/* Editorial hierarchy: keep the asymmetric photography and original image ratios. */
.eyebrow{font-size:11px;color:var(--rw-muted)}
.hero-foot,.city small,.tools small{font-size:12px;line-height:1.85;color:var(--rw-muted)}
.city-copy>p:not(.eyebrow){font-size:15px;line-height:1.9}
.section-intro{font-size:16px;max-width:620px}
.chapter{padding-block:var(--rw-section-space)}
.city h3{font-size:clamp(23px,2vw,28px);text-wrap:balance}
.hero h1,.living h2,.section-top h2{text-wrap:balance}
.primary{transition:background var(--rw-fast),box-shadow var(--rw-fast)}
.primary:active{box-shadow:inset 0 0 0 2px #ffffff55}
.text-link,.city h3 a{text-decoration-thickness:1px;transition:text-decoration-color var(--rw-fast)}
.city h3 a:hover{text-decoration:underline;text-underline-offset:6px}
@media(max-width:767px){.section-intro{font-size:15px}.city-copy{padding:18px 0 8px}.city:nth-child(n){padding-bottom:32px}.hero-foot{font-size:12px}}

</style>
