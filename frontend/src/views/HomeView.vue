<script setup>
import { onMounted, onBeforeUnmount, ref } from 'vue'
import { prefersReducedMotion } from '@/utils/visual'
import { GUIDE_SECTIONS } from '@/data/islandGuide'
import { useIslandTime } from '@/composables/useIslandTime'
import { useUserStore } from '@/stores/user'
import IslandFlipbook from '@/components/IslandFlipbook.vue'
import JyIcon from '@/components/icons/JyIcon.vue'

const userStore = useUserStore()
const { phase } = useIslandTime()

// 岛上指南手风琴展开状态（复用共享指南数据，与个人主页一致）
const guideOpen = ref(null)

// 功能板块：顺序与岛上指南、全局导航保持一致（身心调理第一、琴音疗心第二）。
// 图标统一用 JyIcon 名称，不再用单字代替。
const modules = [
  {
    label: '身心调理',
    desc: '从身体与情绪状态出发，获得一套日常照料建议',
    reward: '古琴 + 八段锦 + 温和好物',
    icon: 'sun',
    to: '/music/therapy',
    color: '#E1EADF',
  },
  {
    label: '琴音疗心',
    desc: '按五音分类选择适合当下的古琴声音',
    reward: '宫商角徵羽 · 西洋曲谱',
    icon: 'listen',
    to: '/music',
    color: '#E0E9E6',
  },
  {
    label: '日记海岸',
    desc: '写下心事，也可以拾瓶或回看私密内容',
    reward: '日记本、公开漂流瓶与时光胶囊各有清晰去向',
    icon: 'write',
    to: '/diary',
    color: '#E0E9E6',
  },
  {
    label: '情绪日历',
    desc: '记录每天的心情轨迹',
    reward: '按日回看，不把缺失的日子当成低落',
    icon: 'mood',
    to: '/calendar',
    color: '#EAE3D8',
  },
  {
    label: '落叶花坊',
    desc: '落叶归根 · 化作春泥换花种',
    reward: '落叶换花种 · 露水换装扮与小动物',
    icon: 'shop',
    to: '/shop',
    color: '#F0E4D3',
  },
  {
    label: '屿上花田',
    desc: '在静屿种下你的花朵',
    reward: '露水浇灌至花开 · 枯花拾取化作落叶',
    icon: 'flower',
    to: '/garden',
    color: '#EFE1DE',
  },
  {
    label: '我的',
    desc: '查看岛上足迹、资源和个人设置',
    reward: '日记、心情、听曲、花田统计',
    icon: 'badge',
    to: '/profile',
    color: '#E5E1D8',
  },
]

const guideShortcuts = {
  '身心调理': [{ label: '开始调理', to: '/music/therapy' }],
  '琴音疗心': [
    { label: '先听一首', to: '/music/gong' },
    { label: '西洋曲谱', to: '/music/western' },
    { label: '身心调理', to: '/music/therapy' },
  ],
  '日记海岸': [
    { label: '写日记', to: '/diary/write' },
    { label: '拾瓶', to: '/diary/pick' },
    { label: '时光胶囊', to: '/diary/capsule' },
    { label: '回收站', to: '/diary/trash' },
  ],
  '情绪日历': [{ label: '打开日历', to: '/calendar' }],
  '落叶花坊': [{ label: '去花坊', to: '/shop' }],
  '屿上花田': [{ label: '去花田', to: '/garden' }],
  '我的': [{ label: '查看我的岛屿', to: '/profile' }],
}

let titleObserver = null
const observeSectionTitles = () => {
  const titles = Array.from(document.querySelectorAll('.section-title.reveal-title'))
  if (!titles.length) return
  if (prefersReducedMotion() || typeof IntersectionObserver === 'undefined') {
    titles.forEach((el) => el.classList.add('is-revealed'))
    return
  }
  titleObserver = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (!entry.isIntersecting) return
      entry.target.classList.add('is-revealed')
      titleObserver?.unobserve(entry.target)
    })
  }, { threshold: 0.15, rootMargin: '0px 0px -32px 0px' })
  titles.forEach((el) => titleObserver.observe(el))
}

onMounted(observeSectionTitles)
onBeforeUnmount(() => { titleObserver?.disconnect() })
</script>

<template>
  <div class="home">
    <IslandFlipbook :phase="phase" />

    <!-- 未登录：先放登录 / 注册板块，再往下是岛上指南与各功能板块 -->
    <section v-if="!userStore.isLoggedIn" class="home-auth-entry" aria-label="登录或注册">
      <div class="home-auth-entry__copy">
        <p class="home-auth-entry__title">先进入小岛，再开始记录、聆听和照料。</p>
      </div>
      <div class="home-auth-entry__actions">
        <router-link to="/login" class="btn btn--ghost">登录静屿</router-link>
        <router-link to="/register" class="btn btn--primary">注册 / 开启小岛</router-link>
      </div>
    </section>

    <!-- 岛上指南：一册纸面手账，展开后给具体去向 -->
    <section class="guide-section" aria-labelledby="guide-title">
      <header class="section-heading">
        <div class="section-heading__copy">
          <h2 id="guide-title" class="section-title reveal-title">岛上指南</h2>
          <p class="section-subtitle">先看懂每个功能，再决定从哪里开始。</p>
        </div>
      </header>
      <div class="guide-list">
        <div v-for="(s, i) in GUIDE_SECTIONS" :key="s.title" class="guide-card">
          <button
            class="guide-card__head"
            type="button"
            :aria-expanded="guideOpen === i"
            @click="guideOpen = guideOpen === i ? null : i"
          >
            <span class="guide-card__index" aria-hidden="true">{{ String(i + 1).padStart(2, '0') }}</span>
            <span class="guide-card__body">
              <span class="guide-card__title">{{ s.title }}</span>
              <span class="guide-card__desc">{{ s.desc }}</span>
            </span>
            <span class="guide-card__arrow" :class="{ 'guide-card__arrow--open': guideOpen === i }" aria-hidden="true">
              <svg viewBox="0 0 16 16" fill="none"><path d="M3.5 6l4.5 4.5L12.5 6" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round" /></svg>
            </span>
          </button>
          <transition name="guide-expand">
            <div v-if="guideOpen === i" class="guide-card__details">
              <p v-for="(d, j) in s.details" :key="j" class="guide-card__detail">{{ d }}</p>
              <nav v-if="guideShortcuts[s.title]?.length" class="guide-card__actions" :aria-label="`${s.title}快捷入口`">
                <router-link v-for="action in guideShortcuts[s.title]" :key="action.to" :to="action.to" class="guide-card__action">
                  {{ action.label }} <span aria-hidden="true">→</span>
                </router-link>
              </nav>
            </div>
          </transition>
        </div>
      </div>
    </section>

    <!-- 各功能板块：每张卡片是一个独立板块，图标代替单字 -->
    <section class="module-section" aria-label="功能板块">
      <div class="module-grid">
        <router-link v-for="m in modules" :key="m.label" :to="m.to" class="module-card">
          <span class="module-card__glyph" :style="{ background: m.color }" aria-hidden="true">
            <JyIcon :name="m.icon" :size="28" />
          </span>
          <span class="module-card__body">
            <span class="module-card__title">{{ m.label }}</span>
            <span class="module-card__desc">{{ m.desc }}</span>
            <span class="module-card__reward"><i aria-hidden="true"></i>{{ m.reward }}</span>
          </span>
          <span class="module-card__arrow" aria-hidden="true">↗</span>
        </router-link>
      </div>
    </section>
  </div>
</template>

<style scoped>
/* ═══════════════════════════════════════════════════════
   静屿 · 雾海编辑风（v2.8）
   纸面暖白 / 墨色 / 青苔墨绿 / 旧金点缀；大字、细线、留白。
   ═══════════════════════════════════════════════════════ */
.home {
  position: relative;
  z-index: 1;
  max-width: 1240px;
  margin: 0 auto;
  padding: 22px 32px 100px;
}

/* ── 登录 / 注册板块（仅未登录） ──────────────────────── */
.home-auth-entry {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  padding: 24px 26px;
  margin: 0 0 44px;
  border: 1px solid var(--color-border);
  border-radius: 16px;
  background: rgba(255, 252, 246, 0.66);
}
.home-auth-entry__title {
  margin: 0;
  font-family: var(--font-serif);
  font-size: 17px;
  letter-spacing: 0.06em;
  color: var(--color-text-primary);
}
.home-auth-entry__actions { display: flex; gap: 12px; flex-wrap: wrap; }

/* ── 通用章节标题 ───────────────────────────────────── */
.section-heading {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 24px;
  padding-bottom: 24px;
  margin-bottom: 30px;
  border-bottom: 1px solid var(--color-border-strong);
}
.section-heading__copy { min-width: 0; }
.section-title {
  font-family: var(--font-serif);
  font-size: clamp(30px, 3vw, 42px);
  font-weight: 500;
  line-height: 1.2;
  letter-spacing: 0.08em;
  color: var(--color-text-primary);
  text-align: left;
  margin: 0 0 10px;
}
.section-subtitle {
  text-align: left;
  font-size: 13px;
  color: var(--color-text-muted);
  margin: 0;
  letter-spacing: 0.06em;
  line-height: 1.7;
}
.reveal-title {
  letter-spacing: 0.3em;
  transform: translateY(24px);
  opacity: 0;
  transition: letter-spacing 0.9s var(--ease-apple), transform 0.9s var(--ease-apple), opacity 0.9s var(--ease-apple);
}
.reveal-title.is-revealed {
  letter-spacing: 0.08em;
  transform: translateY(0);
  opacity: 1;
}
.guide-section, .module-section { position: relative; }

/* ── 功能板块 ───────────────────────────────────────── */
.module-section { margin: 0 0 40px; }
.module-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
}
.module-card {
  position: relative;
  display: flex;
  align-items: center;
  gap: 18px;
  min-height: 124px;
  padding: 22px 24px;
  text-align: left;
  background: rgba(255, 252, 246, 0.64);
  border: 1px solid var(--color-border);
  border-radius: 14px;
  overflow: hidden;
  transition: transform 0.4s var(--ease-apple), border-color 0.3s, background 0.3s, box-shadow 0.4s var(--ease-apple);
  transform-style: preserve-3d;
}
.module-card:hover {
  background: var(--color-bg-card-hover);
  border-color: var(--color-accent-ring);
  box-shadow: var(--shadow-md);
  color: var(--color-text-primary);
}
.module-card__glyph {
  width: 54px;
  height: 54px;
  flex: 0 0 54px;
  display: grid;
  place-items: center;
  border-radius: 14px;
  border: 1px solid rgba(80, 74, 56, 0.12);
  color: var(--color-accent-dark);
  transform: translateZ(12px);
}
.module-card__body { flex: 1; min-width: 0; transform: translateZ(6px); padding-right: 20px; }
.module-card__title {
  display: block;
  font-family: var(--font-serif);
  font-size: 19px;
  font-weight: 500;
  letter-spacing: 0.09em;
  margin-bottom: 5px;
  color: var(--color-text-primary);
}
.module-card__desc {
  display: block;
  font-size: 12.5px;
  color: var(--color-text-secondary);
  line-height: 1.65;
  margin-bottom: 9px;
  max-width: 36ch;
}
.module-card__reward {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  font-size: 11px;
  color: var(--color-text-muted);
  opacity: 0.92;
  line-height: 1.55;
  letter-spacing: 0.015em;
}
.module-card__reward i {
  width: 4px;
  height: 4px;
  flex: 0 0 4px;
  margin-top: 0.58em;
  border-radius: 50%;
  background: var(--color-gold);
}
.module-card:hover .module-card__reward { color: var(--color-accent-dark); opacity: 1; }
.module-card__arrow {
  position: absolute;
  right: 18px;
  bottom: 16px;
  width: 30px;
  height: 30px;
  display: grid;
  place-items: center;
  border: 1px solid var(--color-border-strong);
  border-radius: 50%;
  color: var(--color-accent-dark);
  font-size: 14px;
  line-height: 1;
  transition: transform 0.3s var(--ease-apple), background 0.25s, color 0.25s, border-color 0.25s;
  transform: translateZ(8px);
}
.module-card:hover .module-card__arrow {
  transform: translate(2px, -2px) translateZ(8px);
  background: var(--color-accent);
  border-color: var(--color-accent);
  color: #F7F3E9;
}
.module-card:focus-visible { outline: 2px solid var(--color-accent); outline-offset: 3px; }

/* ── 岛上指南 ───────────────────────────────────────── */
.guide-section { margin: 0 0 84px; }
.guide-list {
  max-width: 960px;
  border: 1px solid var(--color-border-strong);
  border-radius: 18px;
  background: rgba(255, 252, 246, 0.66);
  overflow: hidden;
  box-shadow: 0 26px 60px -44px rgba(36, 40, 31, 0.42);
}
.guide-card {
  background: transparent;
  border: 0;
  border-bottom: 1px solid var(--color-border);
  border-radius: 0;
  box-shadow: none;
}
.guide-card:last-child { border-bottom: 0; }
.guide-card__head {
  display: flex;
  align-items: center;
  gap: 18px;
  width: 100%;
  min-height: 78px;
  padding: 18px 24px;
  text-align: left;
  cursor: pointer;
  transition: background 0.25s var(--ease-soft);
}
.guide-card__head:hover { background: rgba(62, 92, 75, 0.04); }
.guide-card__index {
  width: 28px;
  flex: 0 0 28px;
  font-family: var(--font-latin);
  font-style: italic;
  font-size: 14px;
  letter-spacing: 0.04em;
  color: var(--color-gold);
}
.guide-card__body { flex: 1; min-width: 0; }
.guide-card__title {
  display: block;
  font-family: var(--font-serif);
  font-size: 17px;
  font-weight: 500;
  color: var(--color-text-primary);
  margin-bottom: 3px;
  letter-spacing: 0.08em;
}
.guide-card__desc {
  display: block;
  font-size: 12px;
  color: var(--color-text-muted);
  line-height: 1.65;
  max-width: 62ch;
}
.guide-card__arrow {
  width: 32px;
  height: 32px;
  flex: 0 0 32px;
  display: grid;
  place-items: center;
  border: 1px solid var(--color-border-strong);
  border-radius: 50%;
  color: var(--color-text-secondary);
  transition: transform 0.35s var(--ease-apple), background 0.25s, color 0.25s, border-color 0.25s;
}
.guide-card__arrow svg { width: 15px; height: 15px; display: block; }
.guide-card__arrow--open {
  transform: rotate(180deg);
  background: var(--color-accent);
  border-color: var(--color-accent);
  color: #F7F3E9;
}
.guide-card__details {
  padding: 0 24px 24px 70px;
}
.guide-card__detail {
  font-size: 13px;
  line-height: 1.9;
  color: var(--color-text-secondary);
  margin: 0 0 5px;
  position: relative;
  padding-left: 16px;
}
.guide-card__detail::before {
  content: "";
  position: absolute;
  left: 0;
  top: 0.86em;
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: var(--color-gold);
}
.guide-card__actions { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 16px; }
.guide-card__action {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-height: 44px;
  padding: 9px 15px;
  border: 1px solid var(--color-border-strong);
  border-radius: 999px;
  background: rgba(255, 252, 246, 0.72);
  color: var(--color-accent-dark);
  font-size: 12.5px;
  letter-spacing: 0.03em;
  transition: background 0.25s, color 0.25s, border-color 0.25s;
}
.guide-card__action span { color: var(--color-gold); transition: transform 0.3s var(--ease-apple); }
.guide-card__action:hover { background: var(--color-accent); border-color: var(--color-accent); color: #F7F3E9; }
.guide-card__action:hover span { color: #F7F3E9; transform: translateX(2px); }
.guide-card__head:focus-visible,
.guide-card__action:focus-visible { outline: 2px solid var(--color-accent); outline-offset: -3px; }
.guide-expand-enter-active,
.guide-expand-leave-active {
  transition: all 0.3s var(--ease-soft, ease);
  overflow: hidden;
}
.guide-expand-enter-from,
.guide-expand-leave-to { opacity: 0; transform: translateY(-6px); }

/* ── 平板（769–1024） ───────────────────────────────── */
@media (min-width: 769px) and (max-width: 1024px) {
  .home { padding: 18px 22px 88px; }
  .section-heading { padding-bottom: 20px; margin-bottom: 24px; }
  .section-title { font-size: 34px; }
  .module-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}

/* ── 手机（≤768） ───────────────────────────────────── */
@media (max-width: 768px) {
  .home { padding: 12px 16px 56px; }
  .home-auth-entry { flex-direction: column; align-items: stretch; gap: 14px; padding: 20px; margin-bottom: 32px; }
  .home-auth-entry__actions { flex-direction: column; }
  .home-auth-entry__actions .btn { width: 100%; }
  .section-heading { flex-direction: column; align-items: flex-start; gap: 12px; padding-bottom: 18px; margin-bottom: 22px; }
  .section-title { font-size: 30px; margin-bottom: 8px; letter-spacing: 0.06em; }
  .section-subtitle { font-size: 12px; }

  .module-grid { grid-template-columns: 1fr; gap: 12px; }
  .module-card { min-height: 112px; padding: 18px; gap: 14px; border-radius: 14px; }
  .module-card__glyph { width: 46px; height: 46px; flex-basis: 46px; border-radius: 12px; }
  .module-card__title { font-size: 17px; }
  .module-card__desc { font-size: 11.8px; margin-bottom: 7px; }
  .module-card__reward { font-size: 10.5px; }
  .module-card__arrow { right: 14px; bottom: 13px; width: 28px; height: 28px; font-size: 13px; }

  .guide-section { margin-bottom: 52px; }
  .guide-list { border-radius: 16px; }
  .guide-card__head { min-height: 72px; padding: 16px; gap: 12px; }
  .guide-card__index { width: 22px; flex-basis: 22px; font-size: 12.5px; }
  .guide-card__title { font-size: 16px; }
  .guide-card__desc { font-size: 11.5px; }
  .guide-card__arrow { width: 30px; height: 30px; flex-basis: 30px; }
  .guide-card__details { padding: 0 16px 20px 50px; }
  .guide-card__detail { font-size: 12.5px; line-height: 1.85; }
  .guide-card__actions { gap: 8px; margin-top: 14px; }
  .guide-card__action { padding: 8px 13px; font-size: 12px; }
}

/* 减少动态效果 */
@media (prefers-reduced-motion: reduce) {
  .module-card:hover { transform: none; }
}
</style>
