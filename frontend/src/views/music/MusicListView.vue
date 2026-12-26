<script setup>
import { ref, onMounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import gsap from 'gsap'
import api from '@/api'

const router = useRouter()

// 五音常量（前端写死）
const YIN_INFO = {
  gong: { name: '宫', element: '土', organ: '脾', color: '#C9A792', description: '安神厚德，如大地承载' },
  shang: { name: '商', element: '金', organ: '肺', color: '#D4BE9E', description: '肃降清心，如秋露澄澈' },
  jue: { name: '角', element: '木', organ: '肝', color: '#9DB39A', description: '疏达生发，如春风化雨' },
  zhi: { name: '徵', element: '火', organ: '心', color: '#CC9DA4', description: '温养喜悦，如夏阳和煦' },
  yu: { name: '羽', element: '水', organ: '肾', color: '#96A9B6', description: '润下守静，如冬潭深沉' },
}

// 转为数组便于渲染
// v2.5.3：西洋曲谱并入网格成为第六张卡（与五音卡同款外形）；
// 西洋曲虽各带五音归类，但只在「西洋曲谱」板块展示，不再混进五音页
const yinList = [
  ...Object.entries(YIN_INFO).map(([key, info]) => ({ key, ...info })),
  {
    key: 'western',
    name: '西',
    element: '西', organ: '洋',
    color: '#B2A7B9',
    description: '古琴演绎的西洋经典旋律',
    isWestern: true,
  },
]

// AI 推荐相关
const userInput = ref('')
const loading = ref(false)

// AI 推荐选音
const recommendMusic = async () => {
  const text = userInput.value.trim()
  if (!text) {
    alert('请描述一下你现在的状态～')
    return
  }
  loading.value = true
  try {
    const res = await api.post('/ai/recommend-music', { user_state: text })
    // api 拦截器已解包 response.data，res 即后端 JSON body
    const { yin, reason, available } = res || {}
    if (!available || !YIN_INFO[yin]) {
      alert('暂时无法为你推荐，请稍后再试')
      return
    }
    alert(`AI 为你推荐：${YIN_INFO[yin].name}音\n${reason || ''}`)
    router.push(`/music/${yin}`)
  } catch (e) {
    alert('推荐失败，请稍后再试')
  } finally {
    loading.value = false
  }
}

// 入场动画：卡片 stagger 浮入（只做位移，不设 opacity 初始态，防动画中断后永久不可见）
onMounted(() => {
  nextTick(() => {
    gsap.from('.yin-card', {
      y: 30,
      duration: 0.8,
      stagger: 0.12,
      ease: 'power3.out',
      // 动画结束清掉 inline transform，避免和卡片 hover transition 叠加后
      // 个别卡片停在半路（用户看到「宫」单独凸出、其余没对齐）。
      clearProps: 'transform',
    })
  })
})
</script>

<template>
  <div class="music-list-view">
    <header class="music-header">
      <div class="music-header__copy">
        <span class="kicker">JINGYU · SOUND ATLAS</span>
        <h1 class="music-header__title">以音，安顿此刻。</h1>
        <p class="music-header__sub">五音对应五脏五志，不是处方，只是古人留下的身体地图。<br class="music-header__br">选一个此刻想靠近的声音，听一会儿。</p>
      </div>
      <div class="music-header__aside" aria-hidden="true">
        <span class="music-header__num">六</span>
        <span class="music-header__label">种声音<br>WU YIN · FIVE TONES</span>
      </div>
    </header>

    <!-- 五音 + 西洋曲谱：编辑式声音地图，全部为可聚焦链接 -->
    <section class="yin-grid" aria-label="五音与西洋曲谱">
      <router-link
        v-for="(item, index) in yinList"
        :key="item.key"
        :to="item.isWestern ? '/music/western' : `/music/${item.key}`"
        class="yin-card"
        :class="{ 'yin-card--western': item.isWestern }"
        :style="{ '--card-color': item.color }"
      >
        <span class="yin-card__top">
          <span class="yin-card__index"><i aria-hidden="true">{{ String(index + 1).padStart(2, '0') }}</i> / {{ item.isWestern ? 'WESTERN' : item.key.toUpperCase() }}</span>
          <span class="yin-card__tag">{{ item.isWestern ? '西 · 入静' : `${item.element} · 入${item.organ}` }}</span>
        </span>
        <span class="yin-card__glyph" aria-hidden="true">{{ item.name }}</span>
        <span class="yin-card__body">
          <span class="yin-card__title">{{ item.isWestern ? '西洋曲谱' : `${item.name}音` }}</span>
          <span class="yin-card__desc">{{ item.description }}</span>
          <span class="yin-card__enter">{{ item.isWestern ? '听古琴新声' : '入此音' }} <i aria-hidden="true">↗</i></span>
        </span>
      </router-link>
    </section>

    <!-- 可选 AI 辅助：曲库之后的纸面小站，不抢主路径 -->
    <section class="ai-section" aria-labelledby="ai-title">
      <div class="ai-section__inner">
        <div class="ai-section__copy">
          <span class="ai-section__kicker">OPTIONAL · AI COMPASS</span>
          <h2 id="ai-title" class="ai-section__title">不知道选哪首？</h2>
          <p class="ai-section__subtitle">描述此刻的状态，请 AI 给一个五音方向；不使用 AI 时，直接选上方曲库。</p>
        </div>
        <div class="ai-section__input-row">
          <input
            v-model="userInput"
            class="ai-section__input"
            type="text"
            aria-label="描述此刻的状态，让 AI 给一个五音方向"
            placeholder="例如：焦虑睡不着 / 心烦气躁 / 疲惫乏力"
            @keyup.enter="recommendMusic"
          />
          <button class="ai-section__btn" :disabled="loading" @click="recommendMusic">
            {{ loading ? '推荐中…' : '给我一个方向' }}
          </button>
        </div>
      </div>
    </section>

    <!-- 身心调理入口：问题 → 曲 / 八段锦 / 香囊 / 手串 / 食疗 -->
    <section class="therapy-entry" aria-labelledby="therapy-title">
      <div class="therapy-entry__inner">
        <span class="therapy-entry__kicker">BODY &amp; MIND · 身心同调</span>
        <div class="therapy-entry__copy">
          <h2 id="therapy-title" class="therapy-entry__title">身心调理</h2>
          <p class="therapy-entry__desc">
            说说此刻的身体或情绪，让静屿为你配一曲、一式八段锦、一枚香囊、一串手串和一份温和食疗。
          </p>
        </div>
        <router-link class="therapy-entry__btn" to="/music/therapy">去调理 <span aria-hidden="true">↗</span></router-link>
      </div>
    </section>
  </div>
</template>

<style scoped>
/* ═══════════════════════════════════════════════════════
   琴音疗心 · 声音地图（v2.8 雾海编辑风）
   卡片 = 可点击的“五音标本”：编号、大字、色调、触感。
   ═══════════════════════════════════════════════════════ */
.music-list-view {
  position: relative;
  z-index: 1;
  max-width: 1240px;
  margin: 0 auto;
  padding: 22px 32px 100px;
}

/* ── 页首 ─────────────────────────────────────────────── */
.music-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 32px;
  padding: 30px 0 34px;
  margin-bottom: 30px;
  border-bottom: 1px solid var(--color-border-strong);
}
.music-header__copy { min-width: 0; }
.music-header .kicker { margin-bottom: 16px; }
.music-header__title {
  margin: 0 0 16px;
  font-family: var(--font-serif);
  font-size: clamp(38px, 5vw, 62px);
  font-weight: 500;
  line-height: 1.16;
  letter-spacing: 0.08em;
  color: var(--color-text-primary);
}
.music-header__sub {
  margin: 0;
  font-size: 13.5px;
  line-height: 1.95;
  color: var(--color-text-secondary);
  letter-spacing: 0.04em;
}
.music-header__aside {
  display: flex;
  align-items: center;
  gap: 14px;
  padding-bottom: 4px;
  flex-shrink: 0;
}
.music-header__num {
  font-family: var(--font-serif);
  font-size: 46px;
  line-height: 1;
  color: var(--color-accent);
}
.music-header__label {
  font-family: var(--font-latin);
  font-size: 10px;
  line-height: 1.9;
  letter-spacing: 0.18em;
  color: var(--color-text-muted);
  padding-left: 14px;
  border-left: 1px solid var(--color-border-strong);
}

/* ── 声音地图：桌面 3 列 × 2 行 ─────────────────────────── */
.yin-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px;
}
.yin-card {
  position: relative;
  display: flex;
  flex-direction: column;
  min-height: 252px;
  padding: 22px 24px 22px;
  border-radius: 18px;
  overflow: hidden;
  isolation: isolate;
  color: var(--color-text-primary);
  text-decoration: none;
  background-color: #F3EFE6;
  background: linear-gradient(150deg, color-mix(in srgb, var(--card-color) 66%, #FFFCF6) 0%, color-mix(in srgb, var(--card-color) 28%, #FFFCF6) 52%, #FFFCF6 100%);
  border: 1px solid rgba(80, 74, 56, 0.14);
  box-shadow: 0 20px 44px -36px rgba(36, 40, 31, 0.4);
  transition: transform 0.45s var(--ease-apple), box-shadow 0.45s var(--ease-apple), border-color 0.3s;
}
.yin-card::before {
  content: "";
  position: absolute;
  right: -70px;
  top: -90px;
  width: 220px;
  height: 220px;
  border-radius: 50%;
  border: 1px solid rgba(36, 40, 31, 0.1);
  box-shadow: 0 0 0 24px rgba(255, 255, 255, 0.12), 0 0 0 48px rgba(255, 255, 255, 0.08);
  pointer-events: none;
  z-index: -1;
}
.yin-card:hover {
  transform: translateY(-5px);
  border-color: var(--color-accent-ring);
  box-shadow: 0 30px 56px -30px rgba(36, 40, 31, 0.42);
}
.yin-card:focus-visible { outline: 2px solid var(--color-accent); outline-offset: 3px; }
.yin-card__top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  position: relative;
  z-index: 1;
}
.yin-card__index {
  font-family: var(--font-latin);
  font-size: 10.5px;
  letter-spacing: 0.12em;
  color: var(--color-text-muted);
  font-variant-numeric: tabular-nums;
}
.yin-card__index i { font-style: italic; color: var(--color-gold); }
.yin-card__tag {
  font-family: var(--font-serif);
  font-size: 11px;
  letter-spacing: 0.12em;
  color: var(--color-accent-dark);
  padding: 4px 9px;
  border-radius: 999px;
  border: 1px solid rgba(44, 69, 55, 0.18);
  background: rgba(255, 252, 246, 0.46);
  white-space: nowrap;
}
.yin-card__glyph {
  position: absolute;
  right: 20px;
  top: 46px;
  font-family: var(--font-serif);
  font-size: 116px;
  font-weight: 500;
  line-height: 1;
  color: rgba(29, 36, 28, 0.2);
  pointer-events: none;
  transition: transform 0.6s var(--ease-apple), color 0.4s;
  user-select: none;
}
.yin-card:hover .yin-card__glyph { transform: translate(-4px, -7px); color: rgba(44, 69, 55, 0.34); }
.yin-card__body {
  position: relative;
  z-index: 1;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  margin-top: auto;
  padding-top: 74px;
  max-width: 78%;
}
.yin-card__title {
  display: block;
  font-family: var(--font-serif);
  font-size: 21px;
  font-weight: 600;
  letter-spacing: 0.12em;
  line-height: 1.3;
  color: var(--color-text-primary);
  margin-bottom: 6px;
}
.yin-card__desc {
  display: block;
  font-size: 12.5px;
  line-height: 1.7;
  color: var(--color-text-secondary);
  margin-bottom: 14px;
}
.yin-card__enter {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-family: var(--font-serif);
  font-size: 12px;
  letter-spacing: 0.12em;
  color: var(--color-accent-dark);
  padding-bottom: 3px;
  border-bottom: 1px solid transparent;
  transition: border-color 0.25s;
}
.yin-card__enter i {
  font-family: var(--font-latin);
  font-style: normal;
  font-size: 14px;
  transition: transform 0.35s var(--ease-apple);
}
.yin-card:hover .yin-card__enter { border-color: var(--color-accent-dark); }
.yin-card:hover .yin-card__enter i { transform: translate(2px, -2px); }
.yin-card--western {
  --card-color: #B2A7B9;
  background-color: #E7E1E8;
  background: linear-gradient(150deg, #E7E1E8 0%, #F3EFEA 56%, #FFFCF6 100%);
}
.yin-card--western .yin-card__glyph { font-size: 104px; }

/* ── 可选 AI 区：纸面小站 ───────────────────────────────── */
.ai-section { margin: 36px 0 52px; }
.ai-section__inner {
  position: relative;
  display: grid;
  grid-template-columns: minmax(0, 0.95fr) minmax(0, 1.1fr);
  align-items: center;
  gap: 28px;
  background: rgba(255, 252, 246, 0.76);
  border: 1px solid var(--color-border-strong);
  border-radius: 18px;
  padding: 28px 32px;
  box-shadow: 0 26px 60px -46px rgba(36, 40, 31, 0.4);
  overflow: hidden;
}
.ai-section__inner::before {
  content: "";
  position: absolute;
  left: 0;
  top: 24px;
  bottom: 24px;
  width: 2px;
  background: var(--color-gold);
  opacity: 0.75;
}
.ai-section__kicker {
  display: block;
  font-size: 9.5px;
  font-weight: 600;
  letter-spacing: 0.24em;
  color: var(--color-gold);
  margin-bottom: 9px;
}
.ai-section__title {
  font-family: var(--font-serif);
  font-size: 23px;
  font-weight: 500;
  letter-spacing: 0.08em;
  color: var(--color-text-primary);
  margin: 0 0 8px;
}
.ai-section__subtitle {
  font-size: 12px;
  line-height: 1.8;
  color: var(--color-text-muted);
  margin: 0;
  max-width: 42ch;
}
.ai-section__input-row { display: flex; gap: 10px; align-items: stretch; min-width: 0; }
.ai-section__input {
  flex: 1;
  min-width: 0;
  background: rgba(246, 242, 234, 0.7);
  border: 1px solid var(--color-border-strong);
  border-radius: 8px;
  padding: 12px 14px;
  min-height: 46px;
  font-size: 13px;
  color: var(--color-text-primary);
  outline: none;
  transition: border-color 0.2s, box-shadow 0.2s, background 0.2s;
}
.ai-section__input::placeholder { color: rgba(103, 98, 79, 0.7); }
.ai-section__input:focus {
  border-color: var(--color-accent);
  background: #FFFDF8;
  box-shadow: 0 0 0 3px var(--color-accent-soft);
}
.ai-section__btn {
  flex-shrink: 0;
  min-height: 46px;
  background: var(--color-accent);
  color: #F7F3E9;
  border: 1px solid var(--color-accent);
  border-radius: 8px;
  padding: 0 20px;
  font-family: var(--font-serif);
  font-size: 13.5px;
  font-weight: 500;
  letter-spacing: 0.06em;
  cursor: pointer;
  transition: background 0.25s, transform 0.25s;
  white-space: nowrap;
}
.ai-section__btn:hover:not(:disabled) { background: var(--color-accent-dark); transform: translateY(-1px); }
.ai-section__btn:disabled { opacity: 0.55; cursor: not-allowed; }
.ai-section__btn:focus-visible { outline: 2px solid var(--color-accent-dark); outline-offset: 3px; }

/* ── 身心调理：深墨横幅 ─────────────────────────────────── */
.therapy-entry { margin-top: 0; }
.therapy-entry__inner {
  position: relative;
  display: flex;
  align-items: center;
  gap: 28px;
  overflow: hidden;
  color: #F6F1E6;
  background: linear-gradient(120deg, #1D241C 0%, #27372C 62%, #334C3D 100%);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 22px;
  padding: 34px 38px;
  box-shadow: 0 38px 76px -46px rgba(20, 30, 22, 0.85);
}
.therapy-entry__inner::before {
  content: "";
  position: absolute;
  right: -80px;
  top: -150px;
  width: 360px;
  height: 360px;
  border-radius: 50%;
  border: 1px solid rgba(216, 198, 160, 0.2);
  box-shadow: 0 0 0 34px rgba(216, 198, 160, 0.045), 0 0 0 68px rgba(216, 198, 160, 0.032);
  pointer-events: none;
}
.therapy-entry__kicker {
  position: absolute;
  top: 18px;
  left: 38px;
  font-family: var(--font-latin);
  font-size: 9px;
  letter-spacing: 0.26em;
  color: #D8C6A0;
  opacity: 0.85;
}
.therapy-entry__copy { flex: 1; min-width: 0; position: relative; padding-top: 12px; }
.therapy-entry__title {
  font-family: var(--font-serif);
  font-size: 25px;
  font-weight: 500;
  letter-spacing: 0.1em;
  color: #FAF6EC;
  margin: 0 0 8px;
}
.therapy-entry__desc {
  font-size: 12.5px;
  line-height: 1.85;
  color: rgba(246, 241, 230, 0.68);
  margin: 0;
  max-width: 64ch;
}
.therapy-entry__btn {
  position: relative;
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-height: 44px;
  padding: 0 20px;
  border-radius: 999px;
  background: #F4EEE1;
  color: #1D241C;
  font-family: var(--font-serif);
  font-size: 13.5px;
  font-weight: 500;
  letter-spacing: 0.08em;
  transition: background 0.25s, transform 0.25s, box-shadow 0.25s;
}
.therapy-entry__btn span { font-family: var(--font-latin); font-size: 15px; }
.therapy-entry__btn:hover { background: #FFFDF7; transform: translateY(-2px); box-shadow: 0 14px 26px -16px rgba(0, 0, 0, 0.5); }
.therapy-entry__btn:focus-visible { outline: 2px solid #D8C6A0; outline-offset: 3px; }

/* ── 平板 ─────────────────────────────────────────────── */
@media (min-width: 769px) and (max-width: 1024px) {
  .music-list-view { padding: 18px 22px 88px; }
  .music-header { padding: 22px 0 26px; margin-bottom: 24px; }
  .music-header__title { font-size: 46px; }
  .yin-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; }
  .yin-card { min-height: 238px; }
  .ai-section { margin: 30px 0 40px; }
  .ai-section__inner { grid-template-columns: 1fr; gap: 18px; padding: 26px; }
  .therapy-entry__inner { padding: 32px 30px; }
  .therapy-entry__kicker { left: 30px; }
}

/* ── 手机 ─────────────────────────────────────────────── */
@media (max-width: 768px) {
  .music-list-view { padding: 12px 16px 56px; }
  .music-header { gap: 14px; padding: 18px 0 22px; margin-bottom: 20px; align-items: flex-start; }
  .music-header .kicker { margin-bottom: 12px; font-size: 10px; }
  .music-header__title { font-size: 35px; margin-bottom: 12px; letter-spacing: 0.06em; }
  .music-header__sub { font-size: 12px; line-height: 1.85; }
  .music-header__br { display: none; }
  .music-header__aside { gap: 8px; padding-top: 4px; }
  .music-header__num { font-size: 32px; }
  .music-header__label { font-size: 8px; letter-spacing: 0.12em; padding-left: 9px; }
  .yin-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 11px; }
  .yin-card { min-height: 206px; padding: 15px 14px 16px; border-radius: 15px; }
  .yin-card__top { flex-direction: column; align-items: flex-start; gap: 5px; }
  .yin-card__index { font-size: 9px; letter-spacing: 0.08em; }
  .yin-card__tag { font-size: 10px; padding: 3px 7px; letter-spacing: 0.08em; }
  .yin-card__glyph { font-size: 78px; top: 62px; right: 10px; }
  .yin-card--western .yin-card__glyph { font-size: 70px; }
  .yin-card__body { padding-top: 56px; max-width: 100%; }
  .yin-card__title { font-size: 17px; letter-spacing: 0.08em; margin-bottom: 4px; }
  .yin-card__desc { font-size: 11px; line-height: 1.6; margin-bottom: 10px; }
  .yin-card__enter { font-size: 11px; gap: 5px; }
  .yin-card__enter i { font-size: 12px; }
  .ai-section { margin: 24px 0 34px; }
  .ai-section__inner { grid-template-columns: 1fr; gap: 16px; padding: 22px 20px; border-radius: 16px; }
  .ai-section__title { font-size: 20px; }
  .ai-section__subtitle { font-size: 11.5px; }
  .ai-section__input-row { flex-direction: column; gap: 8px; }
  .ai-section__btn { width: 100%; padding: 12px; }
  .therapy-entry__inner { flex-direction: column; align-items: flex-start; gap: 16px; padding: 32px 22px 24px; border-radius: 18px; }
  .therapy-entry__kicker { top: 16px; left: 22px; font-size: 8px; letter-spacing: 0.2em; }
  .therapy-entry__copy { padding-top: 10px; }
  .therapy-entry__title { font-size: 22px; }
  .therapy-entry__desc { font-size: 12px; }
  .therapy-entry__btn { width: 100%; justify-content: center; }
}
@media (max-width: 360px) {
  .music-header__aside { display: none; }
}
</style>
