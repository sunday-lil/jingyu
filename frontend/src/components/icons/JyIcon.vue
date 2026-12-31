<script setup>
import { iconPaths } from './paths'
defineProps({
  name: { type: String, required: true, validator: value => Object.hasOwn(iconPaths, value) },
  size: { type: [Number, String], default: 24 },
})
</script>

<template>
  <svg :width="size" :height="size" viewBox="0 0 24 24" fill="none" stroke="currentColor"
    stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false" class="jy-icon">
    <path v-for="(path, index) in (iconPaths[name] || [])" :key="index" :d="path" />
  </svg>
</template>

<style scoped>
.jy-icon { display: inline-block; vertical-align: middle; flex-shrink: 0; }
</style>
