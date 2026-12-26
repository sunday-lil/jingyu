<script setup>
import { onMounted, ref, computed, defineAsyncComponent } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { usePlayerStore } from '@/stores/player'
import api from '@/api'
import { gsap } from 'gsap'
import { prefersReducedMotion } from '@/utils/visual'
import { GUIDE_SECTIONS } from '@/data/islandGuide'

// 异步加载 Three.js 浮岛雾海场景（按需加载，减小首屏包）
const HeroScene = defineAsyncComponent(() =>
  import('@/components/HeroScene.vue')
)

const router = useRouter()
const userStore = useUserStore()
const player = usePlayerStore()

// 岛上指南手风琴展开状态（v2.5.0：复用共享指南数据，与个人主页一致）
const guideOpen = ref(null)

// 首屏先给三个常见意图；低频功能按用途分组，不把所有入口平铺成同等优先级。
const quickActions = [
  { label: '先听一首', desc: '点一下就播放已上线古琴曲', icon: '🎵', command: 'play', tone: 'quick-action--listen' },
  { label: '写一篇日记', desc: '默认仅自己可见', icon: '📖', to: '/diary/write', tone: 'quick-action--write' },
  { label: '记下今天心情', desc: '记录一条，不会自动提交', icon: '🗓', to: '/calendar', tone: 'quick-action--mood' },
]
const listenActionLabel = computed(() => {
  if (player.loading) return '正在加载曲目…'
  if (player.current && player.playing) return '正在播放 · 点按暂停'
  if (player.current && !player.playing) return '继续上次播放'
  return '先听一首'
})
const listenActionDesc = computed(() => {
  if (player.loading) return '正在准备播放，稍等一下'
  if (player.current && player.playing) return player.current.title || '正在播放'
  if (player.current) return `${player.current.title || '上次曲目'} · 保留上次位置`
  if (quickTrackLoading.value) return '正在准备可播放曲目…'
  if (quickTrackError.value) return '打开曲库查看可播放曲目'
  return '挑一首已上线的古琴曲'
})
const quickTrack = ref(null)
const quickTrackLoading = ref(true)
const quickTrackError = ref(false)
const listenDisabled = computed(() => player.loading || (!player.current && quickTrackLoading.value))

// 次级探索入口按目的分组；“我的 / 通知”继续留在全局导航，不重复做大卡片。
const modules = [
  {
    label: '日记海岸',
    desc: '写下心事，也可以拾瓶或回看私密内容',
    reward: '普通私密、公开漂流瓶与未来信各有清晰去向',
    icon: '📖', to: '/diary',
    color: 'linear-gradient(135deg, #A8C5E8 0%, #C5D5E8 100%)',
  },
  {
    label: '情绪日历',
    desc: '记录每天的心情轨迹',
    reward: '按日回看，不把缺失的日子当成低落',
    icon: '🗓', to: '/calendar',
    color: 'linear-gradient(135deg, #C5C5E8 0%, #E8D5E8 100%)',
  },
  {
    label: '身心调理',
    desc: '说说不舒服的地方 · 配一曲、一式与温和好物',
    reward: '古琴 + 八段锦 + 香囊/手串/食疗 · 跟练打卡 +1 露水',
    icon: '🌿',
    to: '/music/therapy',
    color: 'linear-gradient(135deg, #B8D8C5 0%, #D8E8C5 100%)',
  },
  {
    label: '落叶花坊',
    desc: '落叶归根 · 化作春泥换花种',
    reward: '落叶换花种 · 露水换装扮与小动物',
    icon: '🍂',
    to: '/shop',
    color: 'linear-gradient(135deg, #E8C5A8 0%, #D5A875 100%)',
  },
  {
    label: '屿上花田',
    desc: '在静屿种下你的花朵',
    reward: '露水浇灌至花开 · 枯花拾取化作落叶',
    icon: '🌸',
    to: '/garden',
    color: 'linear-gradient(135deg, #E8B8C5 0%, #F5D5C5 100%)',
  },
]
const groupedModules = [
  { title: '记录与舒缓', hint: '日记、心情与身心调理', items: modules.slice(0, 3) },
  { title: '照料这座岛', hint: '花田与种植物件', items: modules.slice(3) },
]
const guideShortcuts = {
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
  '身心调理': [{ label: '开始调理', to: '/music/therapy' }],
  '落叶花坊': [{ label: '去花坊', to: '/shop' }],
  '屿上花田': [{ label: '去花田', to: '/garden' }],
  '我的': [{ label: '查看我的岛屿', to: '/profile' }],
}

const prepareQuickTrack = async () => {
  quickTrackLoading.value = true
  quickTrackError.value = false
  try {
    const rows = await api.get('/music')
    const tracks = Array.isArray(rows) ? rows : (rows?.items || [])
    quickTrack.value = tracks.find((track) => track.category === 'classic' && track.playable !== false) || null
    if (!quickTrack.value) quickTrackError.value = true
  } catch {
    quickTrackError.value = true
  } finally {
    quickTrackLoading.value = false
  }
}

const playQuickTrack = () => {
  if (player.current) {
    player.toggle()
    return
  }
  if (!quickTrack.value) {
    router.push('/music')
    return
  }
  // Trigger play directly in the click gesture so browser autoplay policy permits it.
  player.playQueue([quickTrack.value], 0)
}

// ─── 模块卡片 3D 鼠标倾斜 ───
const TILT_MAX = 6
const onModuleCardMove = (e) => {
  if (prefersReducedMotion()) return
  const card = e.currentTarget
  const rect = card.getBoundingClientRect()
  const x = (e.clientX - rect.left) / rect.width - 0.5
  const y = (e.clientY - rect.top) / rect.height - 0.5
  card.style.transform = `perspective(800px) rotateY(${x * TILT_MAX}deg) rotateX(${-y * TILT_MAX}deg) translateY(-4px)`
}
const onModuleCardLeave = (e) => {
  const card = e.currentTarget
  card.style.transform = ''
}

// 点击滚动提示 → 平滑滚到「岛上各处」板块
const scrollToModules = () => {
  document.querySelector('.quick-section')?.scrollIntoView({
    behavior: 'smooth',
    block: 'start',
  })
}

onMounted(() => {
  prepareQuickTrack()
  // Hero 入场动效（只做位移，不设 opacity/scale 初始态，防动画中断后永久不可见）
  const tl = gsap.timeline({ delay: 0.2 })
  tl.from('.hero-verse', { y: 20, duration: 1, ease: 'power3.out' })
    .from('.hero-title', { y: 30, duration: 1.2, ease: 'power4.out' }, '-=0.6')
    .from('.hero__intro', { y: 26, duration: 1, ease: 'power3.out' }, '-=0.9')
    .from('.quick-action', {
      y: 26, duration: 0.65, stagger: 0.07, ease: 'power3.out'
    }, '-=0.4')
    .from('.guide-card', {
      y: 24, duration: 0.6, stagger: 0.06, ease: 'power3.out'
    }, '-=0.4')

  // 岛屿图标持续呼吸
  gsap.to('.hero-icon', {
    scale: 1.06, duration: 4, repeat: -1, yoyo: true, ease: 'sine.inOut'
  })
})
</script>

<template>
  <div class="home">
    <!-- Hero 区：3D 浮岛雾海 + 静屿名称与理念（v2.5.0：左品牌 / 右理念卡） -->
    <section class="hero">
      <HeroScene class="hero__scene" height="520px" />
      <div class="hero__content">
        <!-- v2.4.2：海浪图标（替代原沙滩🏝️，更贴合"静屿"海意） -->
        <div class="hero__brand">
          <div class="hero-icon">🌊</div>
          <p class="hero-verse">"潮声不止，心安自屿。"</p>
          <h1 class="hero-title">静屿</h1>
        </div>
        <!-- v2.5.0：心灵港湾理念卡（私密 · 疗愈 · 生长三句） -->
        <div class="hero__intro">
          <p class="hero__intro-lead">建造一座只属于你的疗愈小岛。</p>
          <p class="hero__intro-body">
            用古琴五音与中医养生，<br>
            把身体和情绪，慢慢安放。
          </p>
        </div>
      </div>
      <button
        type="button"
        class="hero__scroll-hint"
        aria-label="查看常用入口"
        @click="scrollToModules"
      >
        <span>向下，找到常用入口</span>
        <span class="hero__scroll-arrow">↓</span>
      </button>
    </section>

    <!-- 高频入口：首屏后紧接三个主任务，减少“先进模块再找动作” -->
    <section class="quick-section" aria-labelledby="quick-title">
      <div class="quick-section__heading">
        <div>
          <h2 id="quick-title" class="section-title">现在想做什么？</h2>
          <p class="section-subtitle">常用的三件事，直接开始</p>
        </div>
        <router-link to="/profile" class="quiet-link">查看我的岛屿 →</router-link>
      </div>
      <div class="quick-grid">
        <component
          v-for="action in quickActions"
          :key="action.label"
          :is="action.to ? 'router-link' : 'button'"
          :to="action.to"
          type="button"
          class="quick-action card"
          :class="action.tone"
          :disabled="action.command === 'play' && listenDisabled"
          @click="action.command === 'play' ? playQuickTrack() : undefined"
        >
          <span class="quick-action__icon" aria-hidden="true">{{ action.icon }}</span>
          <span class="quick-action__copy">
            <span class="quick-action__label">{{ action.command === 'play' ? listenActionLabel : action.label }}</span>
            <span class="quick-action__desc">{{ action.command === 'play' ? listenActionDesc : action.desc }}</span>
          </span>
          <span class="quick-action__arrow" aria-hidden="true">→</span>
        </component>
      </div>
    </section>

    <!-- 探索入口分组：不再把七个目的地做成同等重量的大卡 -->
    <section class="module-section" aria-labelledby="explore-title">
      <div class="module-section__heading">
        <div>
          <h2 id="explore-title" class="section-title">继续探索</h2>
          <p class="section-subtitle">按此刻需要选择，不必记住入口藏在哪里</p>
        </div>
        <span class="module-section__aside">日记海岸内可进入拾瓶、未来信和回收站</span>
      </div>
      <div class="module-groups">
        <section v-for="group in groupedModules" :key="group.title" class="module-group" :aria-label="group.title">
          <div class="module-group__heading">
            <h3>{{ group.title }}</h3>
            <span>{{ group.hint }}</span>
          </div>
          <div class="module-grid">
            <router-link
              v-for="m in group.items"
              :key="m.label"
              :to="m.to"
              class="module-card"
              @mousemove="onModuleCardMove"
              @mouseleave="onModuleCardLeave"
            >
              <div class="module-card__icon" :style="{ background: m.color }">{{ m.icon }}</div>
              <div class="module-card__body">
                <div class="module-card__title">{{ m.label }}</div>
                <div class="module-card__desc">{{ m.desc }}</div>
                <div class="module-card__reward">✦ {{ m.reward }}</div>
              </div>
              <div class="module-card__arrow">→</div>
            </router-link>
          </div>
        </section>
      </div>
    </section>

    <!-- v2.5.0：岛上指南（复用个人主页的静屿使用指南数据，手风琴折叠） -->
    <section class="guide-section">
      <h2 class="section-title">岛上指南</h2>
      <p class="section-subtitle">每个去处怎么玩 · 一目了然</p>
      <div class="guide-list">
        <div v-for="(s, i) in GUIDE_SECTIONS" :key="i" class="guide-card card">
          <button
            class="guide-card__head"
            type="button"
            :aria-expanded="guideOpen === i"
            @click="guideOpen = guideOpen === i ? null : i"
          >
            <span class="guide-card__icon">{{ s.icon }}</span>
            <span class="guide-card__body">
              <span class="guide-card__title">{{ s.title }}</span>
              <span class="guide-card__desc">{{ s.desc }}</span>
            </span>
            <span class="guide-card__arrow" :class="{ 'guide-card__arrow--open': guideOpen === i }">›</span>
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

    <!-- 未登录引导 -->
    <section v-if="!userStore.isLoggedIn" class="guest-cta card">
      <h3 class="guest-cta__title">第一次来静屿？</h3>
      <p class="guest-cta__desc">注册一个只属于你的小岛空间</p>
      <div class="guest-cta__btns">
        <router-link to="/register" class="btn btn--primary">开启我的岛</router-link>
        <router-link to="/login" class="btn btn--ghost">已有账号</router-link>
      </div>
    </section>
  </div>
</template>

<style scoped>
.home {
  max-width: 1100px;
  margin: 0 auto;
}

/* Hero：3D 场景 + 文字叠加 */
.hero {
  position: relative;
  min-height: 520px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 16px 0 0;
  border-radius: var(--radius-xl, 32px);
  overflow: hidden;
  box-shadow: var(--shadow-lg, 0 12px 40px rgba(139, 123, 94, 0.15));
}
.hero__scene {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  z-index: 1;
}
/* HeroScene 组件自身是 position: relative（可独立使用），
   在首页必须作为整块 hero 的绝对定位背景，否则会变成 flex 子项把文案挤成三列。
   用 :deep 提高优先级，覆盖子组件 scoped 的 .hero-scene 规则与内联高度。 */
.hero :deep(.hero-scene) {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100% !important;
  z-index: 1;
}
.hero__content {
  position: relative;
  z-index: 2;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 56px;
  width: 100%;
  padding: 60px 96px;
  /* 让空白区域可以拖动/点击背后的 3D 浮岛，只有文案卡本身拦截指针 */
  pointer-events: none;
}
.hero__brand,
.hero__intro {
  pointer-events: auto;
}
/* 左侧品牌（🌊 + slogan + 大字），保留原文字投影保证雾海上可读 */
.hero__brand {
  text-align: center;
  text-shadow: 0 2px 12px rgba(249, 246, 240, 0.6),
               0 0 32px rgba(249, 246, 240, 0.4);
}
/* v2.5.0：右侧理念卡（毛玻璃半透明，心灵港湾定位 + 信任点） */
.hero__intro {
  max-width: 320px;
  padding: 26px 28px;
  border-radius: var(--radius-lg, 20px);
  background: rgba(249, 246, 240, 0.78);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  border: 1px solid rgba(255, 255, 255, 0.55);
  box-shadow: 0 8px 32px rgba(139, 123, 94, 0.12);
  text-align: left;
}
.hero__intro-lead {
  font-family: var(--font-serif);
  font-size: 16px;
  font-weight: 600;
  color: var(--color-text-primary);
  letter-spacing: 0.08em;
  margin: 0 0 12px;
}
.hero__intro-body {
  font-size: 13.5px;
  line-height: 2;
  color: var(--color-text-secondary);
  margin: 0;
}
.hero-icon {
  font-size: 56px;
  display: inline-block;
  margin-bottom: 16px;
  filter: drop-shadow(0 4px 12px rgba(168, 197, 232, 0.5));
}
.hero-verse {
  font-family: var(--font-serif);
  font-size: 15px;
  color: var(--color-text-secondary);
  font-style: italic;
  margin-bottom: 16px;
  letter-spacing: 0.1em;
}
.hero-title {
  font-family: var(--font-serif);
  font-size: clamp(48px, 8vw, 80px);
  font-weight: 400;
  letter-spacing: 0.2em;
  color: var(--color-text-primary);
  margin: 0;
}

/* 向下滚动提示（可点击） */
.hero__scroll-hint {
  position: absolute;
  bottom: 18px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 3;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 8px 16px;
  border: none;
  background: transparent;
  font-family: var(--font-serif);
  font-size: 12px;
  color: var(--color-text-muted);
  letter-spacing: 0.15em;
  cursor: pointer;
  animation: scrollHint 2.4s ease-in-out infinite;
  transition: color 0.3s var(--ease-apple), opacity 0.3s var(--ease-apple);
}
.hero__scroll-hint:hover {
  color: var(--color-accent-dark);
  opacity: 1;
}
.hero__scroll-arrow {
  font-size: 14px;
}
@keyframes scrollHint {
  0%, 100% { transform: translateX(-50%) translateY(0); opacity: 0.55; }
  50% { transform: translateX(-50%) translateY(4px); opacity: 0.85; }
}

/* Section 通用 */
.section-title {
  font-family: var(--font-serif);
  font-size: 24px;
  font-weight: 400;
  letter-spacing: 0.15em;
  color: var(--color-text-primary);
  text-align: center;
  margin: 0 0 8px;
}
.section-subtitle {
  text-align: center;
  font-size: 13px;
  color: var(--color-text-muted);
  margin-bottom: 32px;
  letter-spacing: 0.1em;
}

/* 先给意图动作，后给分组目录；避免同时出现两套同权入口。 */
.quick-section { margin: 22px 0 52px; }
.quick-section__heading,
.module-section__heading { display:flex; justify-content:space-between; align-items:end; gap:16px; }
.quick-section__heading .section-title,
.module-section__heading .section-title { text-align:left; }
.quick-section__heading .section-subtitle,
.module-section__heading .section-subtitle { text-align:left; margin-bottom:18px; }
.module-section__aside { color:var(--color-text-muted); font-size:12px; max-width:260px; text-align:right; line-height:1.5; padding-bottom:18px; }
.quiet-link { color:var(--color-accent-dark); font-size:13px; white-space:nowrap; padding:9px 0; }
.quick-grid { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:14px; }
.quick-action { display:flex; align-items:center; gap:14px; padding:20px; min-height:96px; text-decoration:none; transition:transform .2s var(--ease-apple), box-shadow .2s var(--ease-apple); }
.quick-action:hover { transform:translateY(-2px); box-shadow:var(--shadow-md); }
.quick-action:disabled { cursor:wait; opacity:.72; }
.quick-action__icon { width:44px; height:44px; flex:0 0 44px; display:grid; place-items:center; border-radius:14px; background:rgba(184,165,144,.15); font-size:23px; }
.quick-action__copy { min-width:0; flex:1; display:flex; flex-direction:column; gap:4px; }
.quick-action__label { color:var(--color-text-primary); font-family:var(--font-serif); font-size:16px; font-weight:600; }
.quick-action__desc { color:var(--color-text-muted); font-size:12px; line-height:1.45; }
.quick-action__arrow { color:var(--color-accent-dark); font-size:17px; }
.quick-action--listen .quick-action__icon { background:linear-gradient(135deg,#E8D5A8,#D4C18A); }
.quick-action--write .quick-action__icon { background:linear-gradient(135deg,#A8C5E8,#C5D5E8); }
.quick-action--mood .quick-action__icon { background:linear-gradient(135deg,#C5C5E8,#E8D5E8); }

/* 按“照顾此刻 / 照料这座岛”分组，入口仍可直接到达。 */
.module-section { margin:0 0 52px; }
.module-groups { display:grid; gap:28px; }
.module-group__heading { display:flex; align-items:baseline; gap:12px; margin:0 0 12px; }
.module-group__heading h3 { margin:0; font-family:var(--font-serif); font-size:16px; font-weight:600; color:var(--color-text-primary); }
.module-group__heading span { font-size:12px; color:var(--color-text-muted); }
.quick-action:focus-visible,.quiet-link:focus-visible { outline:2px solid var(--color-accent-dark); outline-offset:3px; }
.module-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 20px;
}
.module-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 22px 24px;
  text-align: left;
  transition: transform 0.4s var(--ease-apple), box-shadow 0.4s var(--ease-apple);
  background: var(--color-bg-card);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  transform-style: preserve-3d;
  will-change: transform;
}
.module-card:hover {
  box-shadow: var(--shadow-md);
  color: var(--color-text-primary);
}
.module-card__icon {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  font-size: 28px;
  flex-shrink: 0;
  transform: translateZ(12px);
}
.module-card__body {
  flex: 1;
  min-width: 0;
  transform: translateZ(6px);
}
.module-card__title {
  font-family: var(--font-serif);
  font-size: 19px;
  font-weight: 500;
  letter-spacing: 0.08em;
  margin-bottom: 4px;
}
.module-card__desc {
  font-size: 12.5px;
  color: var(--color-text-muted);
  line-height: 1.5;
}
/* v2.5.0：「怎么玩」奖励行 */
.module-card__reward {
  margin-top: 6px;
  font-size: 11px;
  color: var(--color-text-muted);
  opacity: 0.85;
  line-height: 1.5;
  letter-spacing: 0.02em;
}
.module-card:hover .module-card__reward {
  color: var(--color-accent-dark);
  opacity: 1;
}
.module-card__arrow {
  color: var(--color-text-muted);
  font-size: 18px;
  flex-shrink: 0;
  transition: transform 0.3s var(--ease-apple);
  transform: translateZ(8px);
}
.module-card:hover .module-card__arrow {
  transform: translateX(4px) translateZ(8px);
  color: var(--color-accent-dark);
}

/* 未登录引导 */
.guest-cta {
  text-align: center;
  padding: 40px 28px;
  margin: 60px 0;
}
.guest-cta__title {
  font-family: var(--font-serif);
  font-size: 22px;
  font-weight: 400;
  margin: 0 0 8px;
  letter-spacing: 0.1em;
}
.guest-cta__desc {
  color: var(--color-text-muted);
  margin: 0 0 24px;
}
.guest-cta__btns {
  display: flex;
  gap: 12px;
  justify-content: center;
}

/* ── 岛上指南（v2.5.0：与个人主页同款手风琴）── */
.guide-section {
  margin: 60px 0 0;
}
.guide-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-width: 760px;
  margin: 0 auto;
}
.guide-card {
  padding: 0;
  overflow: hidden;
}
.guide-card__head {
  display: flex;
  align-items: center;
  gap: 14px;
  width: 100%;
  padding: 16px 20px;
  text-align: left;
  cursor: pointer;
  transition: background 0.2s;
}
.guide-card__head:hover {
  background: rgba(184, 165, 144, 0.06);
}
.guide-card__icon {
  font-size: 28px;
  flex-shrink: 0;
}
.guide-card__body {
  flex: 1;
  min-width: 0;
}
.guide-card__title {
  display: block;
  font-family: var(--font-serif, serif);
  font-size: 15px;
  font-weight: 500;
  color: var(--color-text-primary);
  margin-bottom: 2px;
  letter-spacing: 0.05em;
}
.guide-card__desc {
  display: block;
  font-size: 12px;
  color: var(--color-text-muted);
  line-height: 1.5;
}
.guide-card__arrow {
  font-size: 20px;
  color: var(--color-text-muted);
  transition: transform 0.3s var(--ease-soft, ease);
  flex-shrink: 0;
}
.guide-card__arrow--open {
  transform: rotate(90deg);
}
.guide-card__details {
  padding: 0 20px 18px 62px;
}
.guide-card__actions { display:flex; flex-wrap:wrap; gap:8px; margin-top:12px; }
.guide-card__action { display:inline-flex; align-items:center; gap:6px; min-height:44px; padding:9px 13px; border:1px solid var(--color-border); border-radius:999px; background:rgba(255,255,255,.58); color:var(--color-accent-dark); font-size:12px; text-decoration:none; }
.guide-card__action span { color:var(--color-text-muted); }
.guide-card__head:focus-visible,.guide-card__action:focus-visible { outline:2px solid var(--color-accent-dark); outline-offset:3px; }
.guide-card__detail {
  font-size: 12.5px;
  line-height: 1.8;
  color: var(--color-text-secondary);
  margin: 0 0 4px;
  position: relative;
  padding-left: 14px;
}
.guide-card__detail::before {
  content: '·';
  position: absolute;
  left: 0;
  color: var(--color-text-muted);
}
.guide-expand-enter-active,
.guide-expand-leave-active {
  transition: all 0.3s var(--ease-soft, ease);
  overflow: hidden;
}
.guide-expand-enter-from,
.guide-expand-leave-to {
  opacity: 0;
  max-height: 0;
  padding-top: 0;
  padding-bottom: 0;
}
.guide-expand-enter-to,
.guide-expand-leave-from {
  max-height: 500px;
}

/* 响应式：三档断点（手机 ≤768 / 平板 769-1024 / 桌面 ≥1025） */

/* ── 平板（769-1024px）：紧凑布局 ── */
@media (min-width: 769px) and (max-width: 1024px) {
  .home {
    max-width: 960px;
  }
  .hero {
    min-height: 440px;
    margin: 12px 0 0;
  }
  .hero__content {
    padding: 48px 20px;
    gap: 32px;
  }
  .hero__intro {
    max-width: 280px;
    padding: 22px 24px;
  }
  .hero-icon {
    font-size: 48px;
  }
  .hero-title {
    font-size: clamp(44px, 7vw, 64px);
  }
  .module-grid {
    grid-template-columns: repeat(2, 1fr);
    gap: 14px;
  }
  .quick-grid { gap:12px; }
  .quick-action { padding:16px 14px; gap:10px; }
  .quick-action__icon { width:40px; height:40px; flex-basis:40px; }
  .module-card {
    padding: 18px 20px;
  }
  .guest-cta__btns {
    flex-wrap: wrap;
  }
}

/* ── 移动端（≤768px）：手机竖屏，差异化布局 ── */
@media (max-width: 768px) {
  .home {
    max-width: 100%;
    padding: 0 12px;
  }
  .hero {
    min-height: 380px;
    min-height: min(380px, 60svh);
    margin: 8px 0 0;
    border-radius: var(--radius-lg, 20px);
  }
  .hero__content {
    flex-direction: column;
    justify-content: center;
    gap: 22px;
    padding: 32px 16px;
  }
  .hero__intro {
    max-width: 100%;
    width: 100%;
    padding: 20px 22px;
    text-align: center;
  }
  .hero__intro-lead {
    font-size: 15px;
  }
  .hero__intro-body {
    font-size: 12.5px;
    line-height: 1.9;
  }
  .hero-icon {
    font-size: 40px;
    margin-bottom: 10px;
  }
  .hero-verse {
    font-size: 13px;
    margin-bottom: 10px;
  }
  .hero-title {
    font-size: clamp(36px, 11vw, 52px);
    margin: 0 0 12px;
  }
  .hero__scroll-hint {
    display: none;
  }
  /* 手机上 3D 控制条/提示会压住理念卡；触屏本身可拖拽，直接隐藏 */
  .hero :deep(.scene-controls),
  .hero :deep(.scene-hint) {
    display: none;
  }

  .section-title {
    font-size: 20px;
  }
  .section-subtitle {
    font-size: 12px;
    margin-bottom: 20px;
  }

  .quick-section { margin:18px 0 34px; }
  .quick-section__heading,
  .module-section__heading { align-items:flex-start; }
  .quiet-link { font-size:12px; padding-top:6px; }
  .quick-grid { grid-template-columns:1fr; gap:10px; }
  .quick-action { min-height:76px; padding:14px 16px; }
  .quick-action__label { font-size:15px; }
  .quick-action__desc { font-size:12px; }
  .module-section__heading { display:block; }
  .module-section__aside { display:block; text-align:left; padding-bottom:12px; }

  /* 分组内入口保持可扫描；主要动作已在首屏提供直接入口。 */
  .module-section {
    margin: 32px 0;
  }
  .module-groups { gap:20px; }
  .module-group__heading { margin-bottom:9px; }
  .module-card__reward { display:none; }
  .module-grid {
    grid-template-columns: 1fr;
    gap: 12px;
  }
  .module-card {
    padding: 16px 18px;
    gap: 14px;
  }
  .module-card__icon {
    width: 48px;
    height: 48px;
    font-size: 24px;
  }
  .module-card__title {
    font-size: 17px;
    margin-bottom: 2px;
  }
  .module-card__desc {
    font-size: 12px;
  }

  /* 未登录引导：紧凑 */
  .guest-cta {
    padding: 28px 20px;
    margin: 32px 0;
  }

  /* 岛上指南：紧凑，明细缩进改平铺 */
  .guide-section {
    margin: 32px 0 0;
  }
  .guide-list {
    gap: 10px;
  }
  .guide-card__head {
    padding: 14px 16px;
    gap: 12px;
  }
  .guide-card__icon {
    font-size: 24px;
  }
  .guide-card__details {
    padding: 0 16px 14px 16px;
  }
  .guest-cta__title {
    font-size: 19px;
  }
  .guest-cta__desc {
    font-size: 13px;
    margin: 0 0 18px;
  }
  .guest-cta__btns {
    flex-direction: column;
    gap: 8px;
  }
  .guest-cta__btns .btn {
    width: 100%;
  }
}

/* reduced-motion：关 3D 倾斜 + 关滚动提示动画 */
@media (prefers-reduced-motion: reduce) {
  .module-card {
    transition: box-shadow 0.4s;
  }
  .hero__scroll-hint {
    animation: none;
    opacity: 0.5;
  }
}
</style>
