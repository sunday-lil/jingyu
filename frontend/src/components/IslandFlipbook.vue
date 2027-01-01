<script setup>
import { defineAsyncComponent } from 'vue'

// 异步加载 Three.js 浮岛雾海场景（按需加载，减小首屏包）
const HeroScene = defineAsyncComponent(() => import('./HeroScene.vue'))

defineProps({ phase: { type: String, default: 'day' } })
</script>

<template>
  <section class="island-book" aria-labelledby="hero-title">
    <!-- 标题独立成区：上方不放任何小字、不画方框；品牌诗保留在标题下方 -->
    <header class="island-book__header">
      <div class="island-book__brand">
        <h1 id="hero-title" class="hero-title"><span>静</span><span>屿</span></h1>
        <p class="island-book__motto">潮声不止，心安自屿。</p>
      </div>
    </header>

    <!-- 左页介绍、右页动态浮岛：各占一页，互不遮挡 -->
    <div class="island-book__spread">
      <div class="island-book__page island-book__page--text">
        <p class="island-book__lead">为心，留一处留白。</p>
        <p class="island-book__copy">用古琴五音与中医养生，把身体和情绪，慢慢安放。</p>
        <p class="island-book__copy island-book__copy--soft">这里也有一座可以慢慢照料的小岛。</p>
      </div>
      <div class="island-book__page island-book__page--scene">
        <HeroScene :phase="phase" height="100%" />
      </div>
    </div>
  </section>
</template>

<style scoped>
.island-book { margin: 0 0 44px; }

.island-book__header {
  padding: 18px 0 22px;
  margin-bottom: 22px;
  border-bottom: 1px solid var(--color-border);
}
.hero-title {
  display: flex;
  gap: 0.08em;
  margin: 0;
  padding: 0;
  border: 0;
  background: none;
  box-shadow: none;
  font-family: var(--font-serif);
  font-size: clamp(64px, 8vw, 112px);
  font-weight: 500;
  line-height: 1.05;
  letter-spacing: 0.04em;
  color: var(--color-text-primary);
}
.hero-title span:last-child { color: var(--color-accent); }
.island-book__brand { display: flex; flex-direction: column; gap: 12px; }
.island-book__motto {
  margin: 0;
  font-family: var(--font-serif);
  font-size: 15px;
  letter-spacing: 0.12em;
  color: var(--color-text-muted);
}

.island-book__spread {
  display: grid;
  grid-template-columns: minmax(0, 0.85fr) minmax(0, 1.15fr);
  border: 1px solid var(--color-border);
  border-radius: 20px;
  overflow: hidden;
  background: var(--color-bg-card);
  box-shadow: 0 30px 70px -52px rgba(36, 40, 31, 0.5);
}
.island-book__page { min-width: 0; }
.island-book__page--text {
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 12px;
  padding: 40px 44px;
  border-right: 1px solid var(--color-border);
  background:
    linear-gradient(90deg, rgba(36, 40, 31, 0.04) 0%, rgba(36, 40, 31, 0) 18%),
    rgba(255, 252, 246, 0.7);
}
.island-book__page--text p { margin: 0; }
.island-book__lead {
  font-family: var(--font-serif);
  font-size: clamp(24px, 2.6vw, 32px);
  line-height: 1.35;
  letter-spacing: 0.06em;
  color: var(--color-text-primary);
  margin-bottom: 6px !important;
}
.island-book__copy {
  font-size: 14.5px;
  line-height: 1.9;
  color: var(--color-text-secondary);
  max-width: 30em;
}
.island-book__copy--soft { color: var(--color-text-muted); }
.island-book__page--scene { position: relative; height: 440px; }
.island-book__page--scene :deep(.hero-scene) {
  height: 100% !important;
  border-radius: 0;
  box-shadow: none;
}

@media (min-width: 769px) and (max-width: 1024px) {
  .island-book__page--scene { height: 380px; }
  .island-book__page--text { padding: 32px 34px; }
}

@media (max-width: 768px) {
  .island-book { margin-bottom: 32px; }
  .island-book__header { padding: 8px 0 18px; margin-bottom: 18px; }
  .island-book__motto { font-size: 13.5px; }
  .island-book__spread { grid-template-columns: 1fr; }
  .island-book__page--text {
    padding: 26px 22px;
    border-right: 0;
    border-bottom: 1px solid var(--color-border);
  }
  .island-book__page--scene { height: 320px; }
  .island-book__lead { font-size: 22px; }
  .island-book__copy { font-size: 13.5px; }
}
</style>
