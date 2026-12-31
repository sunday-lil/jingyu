<script setup>
defineProps({
  glyph: { type: String, default: '屿' },
  title: { type: String, default: '' },
  desc: { type: String, default: '' },
})
</script>

<template>
  <div class="ui-empty-state">
    <span class="ui-empty-state__seal" aria-hidden="true">{{ glyph }}</span>
    <p v-if="title" class="ui-empty-state__title">{{ title }}</p>
    <p v-if="desc" class="ui-empty-state__desc">{{ desc }}</p>
    <slot name="action" />
  </div>
</template>

<style scoped>
.ui-empty-state { text-align: center; padding: 48px 20px; color: var(--color-text-muted); }
.ui-empty-state__seal { display: inline-grid; place-items: center; width: 44px; height: 44px; border-radius: 3px; background: var(--color-accent); color: #F7F3E9; font-family: var(--font-serif); font-size: 22px; margin-bottom: 14px; }
.ui-empty-state__title { font-family: var(--font-serif); font-size: 22px; letter-spacing: .08em; color: var(--color-text-primary); margin: 0 0 8px; }
.ui-empty-state__desc { font-size: 13px; line-height: 1.8; margin: 0 0 16px; }
</style>
