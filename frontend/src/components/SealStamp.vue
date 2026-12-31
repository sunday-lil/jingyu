<script setup>
import { onUnmounted } from 'vue'
import { useSeal } from '@/composables/useSeal'
import { usePlayerStore } from '@/stores/player'

const { current, clear } = useSeal()
const player = usePlayerStore()
onUnmounted(clear)
</script>

<template>
  <div class="seal-feedback" :class="{ 'seal-feedback--player': player.current }" role="status" aria-live="polite" aria-atomic="true">
    <Transition name="seal" mode="out-in">
      <span v-if="current" :key="current.id" class="seal-stamp">{{ current.text }}</span>
    </Transition>
  </div>
</template>

<style scoped>
.seal-feedback { position: fixed; right: 32px; bottom: 32px; z-index: 75; pointer-events: none; }
.seal-feedback--player { bottom: 108px; }
.seal-stamp {
  display: grid; place-items: center; min-width: 56px; min-height: 56px; padding: 8px;
  border-radius: 3px; background: var(--color-accent); color: #F7F3E9;
  font-family: var(--font-serif); font-size: 28px; line-height: 1.2;
  box-shadow: var(--shadow-sm); transform: rotate(-3deg);
}
.seal-enter-active { transition: transform 420ms var(--ease-soft), opacity 420ms var(--ease-soft); }
.seal-leave-active { transition: opacity 180ms ease; }
.seal-enter-from { transform: scale(1.35) rotate(-6deg); opacity: 0; }
.seal-leave-to { opacity: 0; }
@media (max-width: 768px) {
  .seal-feedback { right: 16px; bottom: calc(100px + env(safe-area-inset-bottom)); }
  .seal-feedback--player { bottom: calc(180px + env(safe-area-inset-bottom)); }
}
@media (prefers-reduced-motion: reduce) {
  .seal-enter-active, .seal-leave-active { transition: none; }
  .seal-enter-from { transform: rotate(-3deg); opacity: 1; }
}
</style>
