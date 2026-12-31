<script setup>
import { onMounted, onBeforeUnmount, ref, computed, defineAsyncComponent } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { usePlayerStore } from '@/stores/player'
import api from '@/api'
import { gsap } from 'gsap'
import { prefersReducedMotion } from '@/utils/visual'
import { GUIDE_SECTIONS } from '@/data/islandGuide'
import { useIslandTime } from '@/composables/useIslandTime'

// 异步加载 Three.js 浮岛雾海场景（按需加载，减小首屏包）
const HeroScene = defineAsyncComponent(() =>
  import('@/components/HeroScene.vue')
)

const router = useRouter()
const userStore = useUserStore()
const player = usePlayerStore()
const { phase } = useIslandTime()
const heroBrandEl = ref(null)
let parallaxRaf = 0
const updateHeroParallax = () => {
  parallaxRaf = 0
  const el = heroBrandEl.value
  if (!el) return
  if (prefersReducedMotion() || window.matchMedia('(max-width: 768px)').matches) {
    el.style.transform = ''
    el.style.opacity = ''
    return
  }
  const progress = Math.min(1, Math.max(0, window.scrollY / 600))
  el.style.transform = `translate3d(0, -${progress * 42}px, 0)`
  el.style.opacity = `${Math.max(0.15, 1 - progress * 0.9)}`
}
const onHeroScroll = () => {
  if (!parallaxRaf) parallaxRaf = requestAnimationFrame(updateHeroParallax)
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

// 岛上指南手风琴展开状态（v2.5.0：复用共享指南数据，与个人主页一致）
const guideOpen = ref(null)
// 此刻问候：给首页一点“有人在这里”的时间感，不伪造数据。
const dayPart = computed(() => {
  const h = new Date().getHours()
  if (h < 5) return '夜深'
  if (h < 9) return '晨雾'
  if (h < 12) return '上午'
  if (h < 14) return '午后'
  if (h < 18) return '薄暮'
  if (h < 23) return '入夜'
  return '夜深'
})

// 首屏先给三个常见意图；低频功能按用途分组，不把所有入口平铺成同等优先级。
const quickActions = [
  { label: '先听一首', desc: '点一下就播放已上线古琴曲', glyph: '听', index: '01', command: 'play', tone: 'quick-action--listen' },
  { label: '写一篇日记', desc: '默认仅自己可见', glyph: '记', index: '02', to: '/diary/write', tone: 'quick-action--write' },
  { label: '记下今天心情', desc: '记录一条，不会自动提交', glyph: '心', index: '03', to: '/calendar', tone: 'quick-action--mood' },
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
    icon: '记', to: '/diary',
    color: '#E0E9E6',
  },
  {
    label: '情绪日历',
    desc: '记录每天的心情轨迹',
    reward: '按日回看，不把缺失的日子当成低落',
    icon: '心', to: '/calendar',
    color: '#EAE3D8',
  },
  {
    label: '身心调理',
    desc: '说说不舒服的地方 · 配一曲、一式与温和好物',
    reward: '古琴 + 八段锦 + 香囊/手串/食疗 · 跟练打卡 +1 露水',
    icon: '养',
    to: '/music/therapy',
    color: '#E1EADF',
  },
  {
    label: '落叶花坊',
    desc: '落叶归根 · 化作春泥换花种',
    reward: '落叶换花种 · 露水换装扮与小动物',
    icon: '坊',
    to: '/shop',
    color: '#F0E4D3',
  },
  {
    label: '屿上花田',
    desc: '在静屿种下你的花朵',
    reward: '露水浇灌至花开 · 枯花拾取化作落叶',
    icon: '田',
    to: '/garden',
    color: '#EFE1DE',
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
  const reduce = prefersReducedMotion()
  if (!reduce) {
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
  }
  window.addEventListener('scroll', onHeroScroll, { passive: true })
  window.addEventListener('resize', onHeroScroll)
  onHeroScroll()
  observeSectionTitles()
})
onBeforeUnmount(() => {
  window.removeEventListener('scroll', onHeroScroll)
  window.removeEventListener('resize', onHeroScroll)
  if (parallaxRaf) cancelAnimationFrame(parallaxRaf)
  if (titleObserver) titleObserver.disconnect()
  if (heroBrandEl.value) {
    heroBrandEl.value.style.transform = ''
    heroBrandEl.value.style.opacity = ''
  }
})
</script>

<template>
  <div class="home">
    <!-- Hero：3D 浮岛雾海 + 编辑式宋体大字 + 纸面理念卡 -->
    <section class="hero" aria-labelledby="hero-title">
      <HeroScene class="hero__scene" height="620px" :phase="phase" />
      <div class="hero__veil" aria-hidden="true"></div>
      <div class="hero__content">
        <div class="hero__brand" ref="heroBrandEl">
          <div class="hero__eyebrow">
            <span class="hero-icon" aria-hidden="true">
              <svg viewBox="0 0 48 48" fill="none">
                <circle cx="24" cy="24" r="21" stroke="currentColor" stroke-width="1" opacity=".35" />
                <path d="M7 25c5.2-4.6 10.2-4.6 15.4 0s10.2 4.6 18.6 0M7 32c5.2-4.6 10.2-4.6 15.4 0s10.2 4.6 18.6 0" stroke="currentColor" stroke-width="1.35" stroke-linecap="round" />
                <circle cx="18" cy="18" r="2" fill="currentColor" opacity=".75" />
              </svg>
            </span>
            <span class="hero__eyebrow-text">JINGYU <i aria-hidden="true"></i> 心灵港湾</span>
            <span class="hero__daypart">此刻 · {{ dayPart }}</span>
          </div>
          <h1 id="hero-title" class="hero-title"><span>静</span><span>屿</span></h1>
          <p class="hero-verse">潮声不止，心安自屿。</p>
          <div class="hero__rule" aria-hidden="true"><i></i><span>EST. 2026 · A QUIET ISLAND</span></div>
        </div>
        <div class="hero__intro">
          <span class="hero__intro-kicker">为心，留一处留白</span>
          <p class="hero__intro-lead">建造一座只属于你的疗愈小岛。</p>
          <p class="hero__intro-body">
            用古琴五音与中医养生，<br>
            把身体和情绪，慢慢安放。
          </p>
          <div class="hero__intro-meta" aria-hidden="true"><span>五音</span><span>手记</span><span>呼吸</span></div>
        </div>
      </div>
      <div class="hero__side-note" aria-hidden="true">听风 · 观海 · 见自己</div>
      <button
        type="button"
        class="hero__scroll-hint"
        aria-label="查看常用入口"
        @click="scrollToModules"
      >
        <span>向下散步</span>
        <span class="hero__scroll-arrow" aria-hidden="true">↓</span>
      </button>
    </section>

    <!-- 高频入口：首屏后紧接三个主任务 -->
    <section class="quick-section" aria-labelledby="quick-title">
      <span class="section-index" aria-hidden="true">01</span>
      <header class="section-heading">
        <div class="section-heading__copy">
          <span class="kicker">01 / Begin</span>
          <h2 id="quick-title" class="section-title reveal-title">现在想做什么？</h2>
          <p class="section-subtitle">常用的三件事，直接开始；不必先想清楚该去哪里。</p>
        </div>
        <router-link to="/profile" class="quiet-link">我的岛屿 <span aria-hidden="true">↗</span></router-link>
      </header>
      <div class="quick-grid">
        <component
          v-for="action in quickActions"
          :key="action.label"
          :is="action.to ? 'router-link' : 'button'"
          :to="action.to"
          :type="action.to ? undefined : 'button'"
          class="quick-action"
          :class="action.tone"
          :disabled="action.command === 'play' && listenDisabled"
          @click="action.command === 'play' ? playQuickTrack() : undefined"
        >
          <span class="quick-action__index" aria-hidden="true">{{ action.index }}</span>
          <span class="quick-action__glyph" aria-hidden="true">{{ action.glyph }}</span>
          <span class="quick-action__copy">
            <span class="quick-action__label">{{ action.command === 'play' ? listenActionLabel : action.label }}</span>
            <span class="quick-action__desc">{{ action.command === 'play' ? listenActionDesc : action.desc }}</span>
          </span>
          <span class="quick-action__arrow" aria-hidden="true">↗</span>
        </component>
      </div>
    </section>

    <!-- 探索入口：按目的分组的编辑目录，不再是等权大卡 -->
    <section class="module-section" aria-labelledby="explore-title">
      <span class="section-index" aria-hidden="true">02</span>
      <header class="section-heading">
        <div class="section-heading__copy">
          <span class="kicker">02 / Explore</span>
          <h2 id="explore-title" class="section-title reveal-title">继续探索</h2>
          <p class="section-subtitle">按此刻需要选择，不急着一次走完。</p>
        </div>
        <span class="module-section__aside">日记海岸内可进入拾瓶、未来信和回收站</span>
      </header>
      <div class="module-groups">
        <section
          v-for="(group, gi) in groupedModules"
          :key="group.title"
          class="module-group"
          :class="`module-group--${gi + 1}`"
          :aria-label="group.title"
        >
          <div class="module-group__heading">
            <span class="module-group__roman" aria-hidden="true">{{ gi === 0 ? 'I' : 'II' }}</span>
            <h3>{{ group.title }}</h3>
            <span>{{ group.hint }}</span>
          </div>
          <div class="module-grid">
            <router-link
              v-for="(m, idx) in group.items"
              :key="m.label"
              :to="m.to"
              class="module-card"
              @mousemove="onModuleCardMove"
              @mouseleave="onModuleCardLeave"
            >
              <span class="module-card__glyph" :style="{ background: m.color }" aria-hidden="true">{{ m.icon }}</span>
              <span class="module-card__body">
                <span class="module-card__title">{{ m.label }}</span>
                <span class="module-card__desc">{{ m.desc }}</span>
                <span class="module-card__reward"><i aria-hidden="true"></i>{{ m.reward }}</span>
              </span>
              <span class="module-card__num" aria-hidden="true">{{ String(idx + 1).padStart(2, '0') }}</span>
              <span class="module-card__arrow" aria-hidden="true">↗</span>
            </router-link>
          </div>
        </section>
      </div>
    </section>

    <!-- 岛上指南：一册纸面手账，展开后给具体去向 -->
    <section class="guide-section" aria-labelledby="guide-title">
      <span class="section-index" aria-hidden="true">03</span>
      <header class="section-heading">
        <div class="section-heading__copy">
          <span class="kicker">03 / Field Notes</span>
          <h2 id="guide-title" class="section-title reveal-title">岛上指南</h2>
          <p class="section-subtitle">每个去处怎么玩，展开就是一页手账。</p>
        </div>
      </header>
      <div class="guide-list">
        <div v-for="(s, i) in GUIDE_SECTIONS" :key="i" class="guide-card">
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

    <!-- 未登录引导：深墨绿收束横幅 -->
    <section v-if="!userStore.isLoggedIn" class="guest-cta">
      <span class="guest-cta__kicker">YOUR ISLAND AWAITS</span>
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
/* ═══════════════════════════════════════════════════════
   静屿 · 雾海编辑风（v2.8）
   纸面暖白 / 墨色 / 青苔墨绿 / 旧金点缀；大字、细线、留白。
   不再使用大面积毛玻璃与彩色圆形 emoji。
   ═══════════════════════════════════════════════════════ */
.home {
  position: relative;
  z-index: 1;
  max-width: 1240px;
  margin: 0 auto;
  padding: 22px 32px 100px;
}

/* ── Hero ─────────────────────────────────────────────── */
.hero {
  position: relative;
  min-height: 610px;
  display: flex;
  align-items: stretch;
  margin: 0;
  border-radius: 28px;
  overflow: hidden;
  background: #E9E6DB;
  border: 1px solid rgba(255, 255, 255, 0.55);
  box-shadow: 0 46px 90px -55px rgba(36, 40, 31, 0.55), inset 0 1px 0 rgba(255, 255, 255, 0.7);
}
.hero__scene {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  z-index: 1;
}
.hero :deep(.hero-scene) {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100% !important;
  z-index: 1;
  border-radius: 0;
  box-shadow: none;
  background: transparent;
}
.hero :deep(.hero-scene.hero-scene--dawn) {
  background: linear-gradient(180deg, var(--tide-dawn-wash) 0%, transparent 72%), linear-gradient(180deg, var(--color-bg-primary) 0%, var(--color-bg-deep) 100%);
}
.hero :deep(.hero-scene.hero-scene--dusk) {
  background: linear-gradient(180deg, var(--tide-dusk-wash) 0%, transparent 72%), linear-gradient(180deg, var(--color-bg-primary) 0%, var(--color-bg-deep) 100%);
}
.hero :deep(.hero-scene.hero-scene--night) {
  background: linear-gradient(180deg, var(--color-ink) 0%, var(--tide-night-wash) 55%, var(--color-ink) 100%);
}
.hero__veil {
  position: absolute;
  inset: 0;
  z-index: 1;
  pointer-events: none;
  background:
    linear-gradient(90deg, rgba(246, 242, 234, 0.97) 0%, rgba(246, 242, 234, 0.86) 27%, rgba(246, 242, 234, 0.34) 58%, rgba(246, 242, 234, 0) 82%),
    linear-gradient(0deg, rgba(28, 36, 26, 0.22) 0%, rgba(28, 36, 26, 0) 32%);
}
.hero__content {
  position: relative;
  z-index: 2;
  display: grid;
  grid-template-columns: minmax(0, 1fr) 350px;
  align-items: center;
  gap: 40px;
  width: 100%;
  padding: 54px 60px 78px;
  pointer-events: none;
}
.hero__brand,
.hero__intro { pointer-events: auto; }

.hero__eyebrow {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 14px;
  margin-bottom: 34px;
}
.hero-icon {
  display: inline-grid;
  place-items: center;
  width: 44px;
  height: 44px;
  color: var(--color-accent);
  flex-shrink: 0;
}
.hero-icon svg { width: 44px; height: 44px; display: block; }
.hero__eyebrow-text {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.26em;
  color: var(--color-text-secondary);
  text-transform: uppercase;
  white-space: nowrap;
}
.hero__eyebrow-text i { width: 22px; height: 1px; background: var(--color-gold); display: inline-block; }
.hero__daypart {
  padding-left: 14px;
  border-left: 1px solid var(--color-border-strong);
  font-family: var(--font-serif);
  font-size: 11px;
  letter-spacing: 0.16em;
  color: var(--color-accent-dark);
  white-space: nowrap;
}
.hero-title {
  margin: 0;
  display: flex;
  align-items: baseline;
  gap: 0.04em;
  font-family: var(--font-serif);
  font-size: clamp(88px, 11.6vw, 150px);
  font-weight: 500;
  line-height: 0.96;
  letter-spacing: 0.06em;
  color: var(--color-text-primary);
}
.hero-title span:last-child { color: var(--color-accent); }
.hero-verse {
  display: flex;
  align-items: center;
  gap: 16px;
  margin: 30px 0 0;
  font-family: var(--font-serif);
  font-size: 18px;
  font-weight: 500;
  letter-spacing: 0.26em;
  color: var(--color-text-secondary);
}
.hero-verse::before {
  content: "";
  width: 38px;
  height: 1px;
  background: var(--color-gold);
  flex-shrink: 0;
}
.hero__rule {
  display: flex;
  align-items: center;
  gap: 14px;
  max-width: 340px;
  margin-top: 34px;
}
.hero__rule i { flex: 1; height: 1px; background: var(--color-border-strong); }
.hero__rule span {
  font-family: var(--font-latin);
  font-size: 9.5px;
  letter-spacing: 0.28em;
  color: var(--color-text-muted);
  white-space: nowrap;
}

/* 右侧纸面理念卡 */
.hero__intro {
  align-self: end;
  max-width: 350px;
  margin-bottom: 26px;
  padding: 28px 28px 22px 30px;
  background: rgba(255, 252, 246, 0.84);
  backdrop-filter: blur(16px) saturate(115%);
  -webkit-backdrop-filter: blur(16px) saturate(115%);
  border: 1px solid rgba(255, 252, 246, 0.95);
  border-radius: 4px;
  box-shadow: 0 30px 60px -34px rgba(28, 36, 26, 0.55);
  position: relative;
}
.hero__intro::before {
  content: "";
  position: absolute;
  left: 0;
  top: 26px;
  bottom: 26px;
  width: 2px;
  background: var(--color-gold);
  opacity: 0.75;
}
.hero__intro-kicker {
  display: block;
  margin-bottom: 12px;
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 0.24em;
  color: var(--color-accent-dark);
}
.hero__intro-lead {
  font-family: var(--font-serif);
  font-size: 22px;
  font-weight: 500;
  line-height: 1.55;
  letter-spacing: 0.04em;
  color: var(--color-text-primary);
  margin: 0 0 14px;
}
.hero__intro-body {
  font-size: 13px;
  line-height: 2;
  color: var(--color-text-secondary);
  margin: 0 0 20px;
}
.hero__intro-meta {
  display: flex;
  align-items: center;
  gap: 18px;
  padding-top: 14px;
  border-top: 1px solid var(--color-border);
  font-family: var(--font-serif);
  font-size: 11.5px;
  letter-spacing: 0.24em;
  color: var(--color-text-muted);
}
.hero__intro-meta span { display: inline-flex; align-items: center; gap: 18px; }
.hero__intro-meta span + span::before {
  content: "·";
  color: var(--color-gold);
  letter-spacing: 0;
}
.hero__side-note {
  position: absolute;
  right: 24px;
  top: 30px;
  z-index: 2;
  writing-mode: vertical-rl;
  font-family: var(--font-serif);
  font-size: 11px;
  letter-spacing: 0.34em;
  color: rgba(36, 40, 31, 0.5);
  pointer-events: none;
}
.hero__scroll-hint {
  position: absolute;
  left: 50%;
  bottom: 20px;
  transform: translateX(-50%);
  z-index: 3;
  display: inline-flex;
  align-items: center;
  gap: 10px;
  min-height: 38px;
  padding: 6px 8px 6px 16px;
  border: 1px solid rgba(255, 252, 246, 0.65);
  border-radius: 999px;
  background: rgba(255, 252, 246, 0.45);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  font-family: var(--font-serif);
  font-size: 11px;
  letter-spacing: 0.18em;
  color: var(--color-text-secondary);
  transition: background 0.3s var(--ease-soft), border-color 0.3s;
}
.hero__scroll-hint:hover {
  background: rgba(255, 252, 246, 0.82);
  border-color: var(--color-border-strong);
  color: var(--color-accent-dark);
}
.hero__scroll-arrow {
  display: inline-grid;
  place-items: center;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: rgba(36, 40, 31, 0.08);
  font-size: 13px;
  animation: scrollNudge 2.4s ease-in-out infinite;
}
@keyframes scrollNudge {
  0%, 100% { transform: translateY(0); opacity: 0.7; }
  50% { transform: translateY(3px); opacity: 1; }
}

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
.section-heading .kicker { margin-bottom: 14px; }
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
.section-index {
  position: absolute;
  right: 0;
  top: -0.32em;
  font-family: var(--font-serif);
  font-size: 72px;
  line-height: 1;
  font-weight: 500;
  color: var(--color-gold);
  opacity: 0.18;
  pointer-events: none;
  user-select: none;
}
.quick-section, .module-section, .guide-section { position: relative; }

/* ── 01 高频入口 ────────────────────────────────────── */
.quick-section { margin: 76px 0 86px; }
.quiet-link {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-height: 44px;
  padding: 0 2px 0 18px;
  color: var(--color-accent-dark);
  font-family: var(--font-serif);
  font-size: 13px;
  letter-spacing: 0.12em;
  white-space: nowrap;
  transition: color 0.25s var(--ease-soft);
}
.quiet-link span { transition: transform 0.3s var(--ease-apple); }
.quiet-link:hover { color: var(--color-accent); }
.quiet-link:hover span { transform: translate(2px, -2px); }
.quick-grid {
  display: grid;
  grid-template-columns: 2fr 1fr;
  grid-template-rows: repeat(2, minmax(148px, auto));
  gap: 16px;
}
.quick-action--listen {
  grid-column: 1;
  grid-row: 1 / span 2;
  min-height: 100%;
}
.quick-action--write { grid-column: 2; grid-row: 1; }
.quick-action--mood { grid-column: 2; grid-row: 2; }
.quick-action {
  position: relative;
  display: flex;
  align-items: center;
  gap: 18px;
  min-height: 148px;
  padding: 24px;
  text-align: left;
  border-radius: 18px;
  overflow: hidden;
  border: 1px solid var(--color-border);
  background: rgba(255, 252, 246, 0.7);
  box-shadow: var(--shadow-sm);
  color: var(--color-text-primary);
  isolation: isolate;
  transition: transform 0.4s var(--ease-apple), box-shadow 0.4s var(--ease-apple), border-color 0.3s, background 0.3s;
}
.quick-action:hover {
  transform: translateY(-3px);
  border-color: var(--color-accent-ring);
  background: var(--color-bg-card-hover);
  box-shadow: var(--shadow-md);
}
.quick-action:disabled { cursor: wait; opacity: 0.72; transform: none; }
.quick-action__index {
  position: absolute;
  top: 16px;
  right: 20px;
  font-family: var(--font-latin);
  font-style: italic;
  font-variant-numeric: tabular-nums;
  font-size: 12px;
  letter-spacing: 0.08em;
  color: var(--color-gold);
  opacity: 0.8;
  pointer-events: none;
}
.quick-action__glyph {
  width: 58px;
  height: 58px;
  flex: 0 0 58px;
  display: grid;
  place-items: center;
  border-radius: 50%;
  border: 1px solid var(--color-border-strong);
  background: rgba(246, 242, 234, 0.55);
  font-family: var(--font-serif);
  font-size: 27px;
  font-weight: 500;
  line-height: 1;
  color: var(--color-accent-dark);
}
.quick-action__copy { min-width: 0; flex: 1; display: flex; flex-direction: column; gap: 7px; padding-right: 4px; }
.quick-action__label {
  color: var(--color-text-primary);
  font-family: var(--font-serif);
  font-size: 20px;
  font-weight: 600;
  letter-spacing: 0.06em;
  line-height: 1.35;
}
.quick-action__desc {
  color: var(--color-text-muted);
  font-size: 12px;
  line-height: 1.65;
  letter-spacing: 0.02em;
}
.quick-action__arrow {
  width: 34px;
  height: 34px;
  flex: 0 0 34px;
  display: grid;
  place-items: center;
  border: 1px solid var(--color-border-strong);
  border-radius: 50%;
  color: var(--color-accent-dark);
  font-size: 16px;
  line-height: 1;
  transition: transform 0.35s var(--ease-apple), background 0.25s, color 0.25s, border-color 0.25s;
}
.quick-action:hover .quick-action__arrow {
  transform: translate(2px, -2px);
  background: var(--color-accent);
  border-color: var(--color-accent);
  color: #F7F3E9;
}

/* 第一张：墨绿主行动卡 + 潮汐同心圆 */
.quick-action--listen {
  background: linear-gradient(135deg, #1D241C 0%, #243228 62%, #2D4134 100%);
  border-color: rgba(255, 255, 255, 0.08);
  color: #F7F3E9;
  box-shadow: 0 34px 64px -36px rgba(20, 30, 22, 0.85);
}
.quick-action--listen::before {
  content: "";
  position: absolute;
  right: -64px;
  top: -82px;
  width: 250px;
  height: 250px;
  border-radius: 50%;
  border: 1px solid rgba(216, 198, 160, 0.24);
  box-shadow: 0 0 0 26px rgba(216, 198, 160, 0.055), 0 0 0 52px rgba(216, 198, 160, 0.04), 0 0 0 78px rgba(216, 198, 160, 0.028);
  pointer-events: none;
  z-index: -1;
}
.quick-action--listen:hover {
  background: linear-gradient(135deg, #1B231B 0%, #26392D 62%, #344A3B 100%);
  border-color: rgba(216, 198, 160, 0.35);
  box-shadow: 0 42px 74px -34px rgba(20, 30, 22, 0.9);
}
.quick-action--listen .quick-action__glyph {
  background: rgba(255, 255, 255, 0.045);
  border-color: rgba(216, 198, 160, 0.36);
  color: #EBDAB8;
}
.quick-action--listen .quick-action__index { color: #D8C6A0; opacity: 0.65; }
.quick-action--listen .quick-action__label { color: #FAF6EC; }
.quick-action--listen .quick-action__desc { color: rgba(247, 243, 233, 0.66); }
.quick-action--listen .quick-action__arrow { color: #F7F3E9; border-color: rgba(247, 243, 233, 0.34); }
.quick-action--listen:hover .quick-action__arrow { background: #F7F3E9; border-color: #F7F3E9; color: #1D241C; }
.quick-action:focus-visible,
.quiet-link:focus-visible { outline: 2px solid var(--color-accent); outline-offset: 3px; }

/* ── 02 探索目录 ────────────────────────────────────── */
.module-section { margin: 0 0 96px; }
.module-section__aside {
  color: var(--color-text-muted);
  font-size: 11px;
  letter-spacing: 0.06em;
  max-width: 250px;
  text-align: right;
  line-height: 1.75;
  padding-bottom: 4px;
  flex-shrink: 0;
}
.module-groups {
  display: grid;
  grid-template-columns: 1.18fr 1fr;
  gap: 52px;
  align-items: start;
}
.module-group--2 {
  padding-left: 44px;
  border-left: 1px solid var(--color-border);
  margin-top: 44px;
}
.module-group__heading {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 10px;
  margin: 0 0 18px;
}
.module-group__roman {
  font-family: var(--font-latin);
  font-style: italic;
  font-size: 14px;
  color: var(--color-gold);
  min-width: 18px;
}
.module-group__heading h3 {
  margin: 0;
  font-family: var(--font-serif);
  font-size: 18px;
  font-weight: 500;
  letter-spacing: 0.12em;
  color: var(--color-text-primary);
}
.module-group__heading > span:last-child {
  font-size: 11.5px;
  color: var(--color-text-muted);
  letter-spacing: 0.04em;
  margin-left: 2px;
}
.module-grid { display: grid; gap: 14px; }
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
  will-change: transform;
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
  font-family: var(--font-serif);
  font-size: 23px;
  font-weight: 500;
  line-height: 1;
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
.module-card__num {
  position: absolute;
  top: 16px;
  right: 20px;
  font-family: var(--font-latin);
  font-style: italic;
  font-size: 12px;
  letter-spacing: 0.06em;
  color: var(--color-gold);
  opacity: 0.65;
  pointer-events: none;
  transform: translateZ(4px);
}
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

/* ── 03 岛上指南 ────────────────────────────────────── */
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

/* ── 未登录引导 ─────────────────────────────────────── */
.guest-cta {
  position: relative;
  overflow: hidden;
  text-align: left;
  padding: 48px 52px;
  margin: 24px 0 0;
  border-radius: 24px;
  color: #F6F1E6;
  background: linear-gradient(120deg, #1D241C 0%, #26352B 58%, #314A3B 100%);
  border: 1px solid rgba(255, 255, 255, 0.08);
  box-shadow: 0 42px 80px -46px rgba(20, 30, 22, 0.85);
}
.guest-cta::before {
  content: "";
  position: absolute;
  right: -100px;
  top: -150px;
  width: 430px;
  height: 430px;
  border-radius: 50%;
  border: 1px solid rgba(216, 198, 160, 0.22);
  box-shadow: 0 0 0 38px rgba(216, 198, 160, 0.055), 0 0 0 76px rgba(216, 198, 160, 0.04), 0 0 0 114px rgba(216, 198, 160, 0.026);
  pointer-events: none;
}
.guest-cta__kicker {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  position: relative;
  margin-bottom: 18px;
  font-family: var(--font-latin);
  font-size: 10px;
  letter-spacing: 0.3em;
  color: #D8C6A0;
}
.guest-cta__kicker::before { content: ""; width: 22px; height: 1px; background: currentColor; opacity: 0.7; }
.guest-cta__title {
  position: relative;
  font-family: var(--font-serif);
  font-size: clamp(28px, 4vw, 44px);
  font-weight: 500;
  margin: 0 0 10px;
  letter-spacing: 0.08em;
  line-height: 1.3;
  color: #FAF6EC;
}
.guest-cta__desc {
  position: relative;
  font-size: 13.5px;
  color: rgba(246, 241, 230, 0.68);
  margin: 0 0 30px;
  letter-spacing: 0.05em;
}
.guest-cta__btns { position: relative; display: flex; gap: 12px; }
.guest-cta__btns .btn--primary { background: #F4EEE1; color: #1D241C; }
.guest-cta__btns .btn--primary:hover { background: #FFFDF7; box-shadow: 0 16px 30px -18px rgba(0, 0, 0, 0.6); }
.guest-cta__btns .btn--ghost { color: #F6F1E6; border-color: rgba(246, 241, 230, 0.32); }
.guest-cta__btns .btn--ghost:hover { color: #FFFDF7; border-color: #F6F1E6; background: rgba(255, 255, 255, 0.06); }

/* ── 平板（769–1024） ───────────────────────────────── */
@media (min-width: 769px) and (max-width: 1024px) {
  .home { padding: 18px 22px 88px; }
  .hero { min-height: 560px; }
  .hero__content { padding: 42px 40px 70px; grid-template-columns: minmax(0, 1fr) 292px; gap: 24px; }
  .hero-title { font-size: clamp(76px, 10.4vw, 112px); }
  .hero-verse { font-size: 16px; letter-spacing: 0.2em; margin-top: 24px; }
  .hero__rule { margin-top: 26px; }
  .hero__intro { padding: 24px 22px 20px 24px; margin-bottom: 18px; }
  .hero__intro-lead { font-size: 19px; }
  .hero__intro-body { font-size: 12.5px; }
  .hero__intro-meta { font-size: 10.5px; gap: 12px; letter-spacing: 0.18em; }
  .hero__intro-meta span { gap: 12px; }
  .hero__side-note { display: none; }
  .quick-section { margin: 58px 0 68px; }
  .quick-grid { grid-template-columns: 1fr 1fr; grid-template-rows: repeat(2, minmax(132px, auto)); }
  .quick-action--listen { grid-column: 1 / -1; grid-row: auto; min-height: 132px; }
  .quick-action--write, .quick-action--mood { grid-column: auto; grid-row: auto; }
  .module-section { margin-bottom: 74px; }
  .module-groups { grid-template-columns: 1fr; gap: 34px; }
  .module-group--2 { padding-left: 0; border-left: 0; margin-top: 0; }
  .module-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .guide-section { margin-bottom: 68px; }
  .section-heading { padding-bottom: 20px; margin-bottom: 24px; }
  .section-title { font-size: 34px; }
}

/* ── 手机（≤768） ───────────────────────────────────── */
@media (max-width: 768px) {
  .home { padding: 12px 16px 56px; }
  .hero { min-height: 600px; border-radius: 22px; }
  .hero__veil {
    background:
      linear-gradient(180deg, rgba(246, 242, 234, 0.95) 0%, rgba(246, 242, 234, 0.8) 38%, rgba(246, 242, 234, 0.25) 66%, rgba(246, 242, 234, 0.48) 100%);
  }
  .hero__content {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 26px;
    padding: 30px 22px 76px;
  }
  .hero__eyebrow { gap: 10px; margin-bottom: 22px; }
  .hero-icon, .hero-icon svg { width: 36px; height: 36px; }
  .hero__eyebrow-text { font-size: 9.5px; letter-spacing: 0.19em; gap: 8px; }
  .hero__eyebrow-text i { width: 14px; }
  .hero__daypart { padding-left: 10px; font-size: 10px; letter-spacing: 0.1em; }
  .hero-title { font-size: clamp(76px, 24vw, 100px); letter-spacing: 0.04em; }
  .hero-verse { font-size: 15.5px; letter-spacing: 0.2em; gap: 12px; margin-top: 20px; }
  .hero-verse::before { width: 26px; }
  .hero__rule { margin-top: 22px; max-width: 260px; }
  .hero__rule span { font-size: 8.5px; letter-spacing: 0.18em; }
  .hero__intro {
    width: 100%;
    max-width: 100%;
    margin: 0;
    padding: 22px 22px 18px 24px;
    background: rgba(255, 252, 246, 0.86);
    box-shadow: 0 20px 42px -30px rgba(28, 36, 26, 0.55);
  }
  .hero__intro-lead { font-size: 19px; margin-bottom: 10px; }
  .hero__intro-body { font-size: 12.5px; line-height: 1.9; margin-bottom: 14px; }
  .hero__intro-meta { padding-top: 12px; font-size: 11px; gap: 14px; letter-spacing: 0.2em; }
  .hero__intro-meta span { gap: 14px; }
  .hero__side-note { display: none; }
  .hero__scroll-hint { bottom: 16px; min-height: 34px; padding: 5px 6px 5px 13px; font-size: 10.5px; }
  .hero__scroll-arrow { width: 22px; height: 22px; font-size: 12px; }

  .section-heading { flex-direction: column; align-items: flex-start; gap: 12px; padding-bottom: 18px; margin-bottom: 22px; }
  .section-heading .kicker { margin-bottom: 10px; font-size: 10px; }
  .section-title { font-size: 30px; margin-bottom: 8px; letter-spacing: 0.06em; }
  .section-subtitle { font-size: 12px; }
  .quiet-link { padding-left: 0; font-size: 12px; }

  .quick-section { margin: 44px 0 54px; }
  .quick-grid { grid-template-columns: 1fr; grid-template-rows: none; gap: 12px; }
  .quick-action--listen, .quick-action--write, .quick-action--mood { grid-column: 1; grid-row: auto; }
  .quick-action { min-height: 112px; padding: 20px; gap: 14px; border-radius: 16px; }
  .quick-action--listen { min-height: 128px; }
  .quick-action__glyph { width: 48px; height: 48px; flex-basis: 48px; font-size: 23px; }
  .quick-action__label { font-size: 18px; }
  .quick-action__desc { font-size: 11.5px; }
  .quick-action__arrow { width: 30px; height: 30px; flex-basis: 30px; font-size: 14px; }
  .quick-action__index { top: 14px; right: 16px; font-size: 11px; }

  .module-section { margin-bottom: 58px; }
  .module-section__aside { display: none; }
  .module-groups { grid-template-columns: 1fr; gap: 30px; }
  .module-group--2 { padding-left: 0; border-left: 0; margin-top: 0; }
  .module-group__heading { gap: 8px; margin-bottom: 14px; }
  .module-group__heading h3 { font-size: 17px; }
  .module-group__heading > span:last-child { font-size: 11px; }
  .module-grid { grid-template-columns: 1fr; gap: 12px; }
  .module-card { min-height: 112px; padding: 18px; gap: 14px; border-radius: 14px; }
  .module-card__glyph { width: 46px; height: 46px; flex-basis: 46px; font-size: 20px; border-radius: 12px; }
  .module-card__title { font-size: 17px; }
  .module-card__desc { font-size: 11.8px; margin-bottom: 7px; }
  .module-card__reward { font-size: 10.5px; }
  .module-card__num { top: 13px; right: 15px; font-size: 11px; }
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

  .guest-cta { padding: 32px 24px; margin-top: 16px; border-radius: 20px; }
  .guest-cta__kicker { font-size: 9px; letter-spacing: 0.24em; margin-bottom: 14px; }
  .guest-cta__title { font-size: 27px; }
  .guest-cta__desc { font-size: 12.5px; margin-bottom: 24px; }
  .guest-cta__btns { flex-direction: column; gap: 9px; }
  .guest-cta__btns .btn { width: 100%; }
}

/* 减少动态效果：关滚动提示动画 */
@media (prefers-reduced-motion: reduce) {
  .hero__scroll-arrow { animation: none; }
  .quick-action:hover, .module-card:hover { transform: none; }
}
</style>
