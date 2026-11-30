<script setup lang="ts">
withDefaults(defineProps<{
 sources: readonly {title:string;url?:string;checkedAt?:string}[]
 ordered?:boolean
 suffix?:string
 showCheckedAt?:boolean
}>(),{ordered:false,suffix:'',showCheckedAt:false})
</script>
<template><component :is="ordered?'ol':'ul'"><li v-for="source in sources" :key="source.url || source.title"><a v-if="source.url" :href="source.url" target="_blank" rel="noopener noreferrer">{{source.title}}{{suffix}}</a><span v-else>{{source.title}}</span><small v-if="showCheckedAt && source.checkedAt">核验：{{source.checkedAt}}</small></li></component></template>
