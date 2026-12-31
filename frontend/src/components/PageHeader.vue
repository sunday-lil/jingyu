<script setup>
defineProps({
  kicker: { type: String, default: '' },
  title: { type: String, required: true },
  verse: { type: String, default: '' },
})
</script>

<template>
  <header class="ui-page-header">
    <slot name="back" />
    <span v-if="kicker" class="ui-page-header__kicker">{{ kicker }}</span>
    <h1 class="ui-page-header__title">{{ title }}</h1>
    <p v-if="verse" class="ui-page-header__verse">{{ verse }}</p>
    <slot />
  </header>
</template>

<style scoped>
.ui-page-header { padding: 30px 0 34px; margin-bottom: 30px; border-bottom: 1px solid var(--color-border-strong); }
.ui-page-header__kicker { display: block; font-size: var(--text-xs); letter-spacing: .2em; color: var(--color-gold); margin-bottom: 10px; }
.ui-page-header__title { font-family: var(--font-serif); font-size: clamp(38px, 5vw, 62px); font-weight: 500; line-height: 1.16; letter-spacing: .08em; color: var(--color-text-primary); margin: 0 0 10px; }
.ui-page-header__verse { font-size: var(--text-sm); line-height: 1.9; color: var(--color-text-secondary); margin: 0; }
@media (max-width: 768px) { .ui-page-header__title { font-size: 35px; } }
</style>
