<script setup>
import { ref, onMounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import gsap from 'gsap'
import api from '@/api'

const router = useRouter()

// 五音常量（前端写死）
const YIN_INFO = {
  gong: { name: '宫', element: '土', organ: '脾', color: '#E8B8A8', description: '安神厚德，如大地承载' },
  shang: { name: '商', element: '金', organ: '肺', color: '#E8C5A8', description: '肃降清心，如秋露澄澈' },
  jue: { name: '角', element: '木', organ: '肝', color: '#A8C5A0', description: '疏达生发，如春风化雨' },
  zhi: { name: '徵', element: '火', organ: '心', color: '#E8A8B8', description: '温养喜悦，如夏阳和煦' },
  yu: { name: '羽', element: '水', organ: '肾', color: '#A8B8C5', description: '润下守静，如冬潭深沉' },
}

// 转为数组便于渲染
// v2.5.3：西洋曲谱并入网格成为第六张卡（与五音卡同款外形）；
// 西洋曲虽各带五音归类，但只在「西洋曲谱」板块展示，不再混进五音页
const yinList = [
  ...Object.entries(YIN_INFO).map(([key, info]) => ({ key, ...info })),
  {
    key: 'western',
    name: '🎼',
    element: '西', organ: '洋',
    color: '#C5D8E8',
    description: '古琴演绎的西洋经典旋律',
    isWestern: true,
  },
]

// AI 推荐相关
const userInput = ref('')
const loading = ref(false)

// 跳转到详情页
const goToDetail = (key) => {
  router.push(`/music/${key}`)
}

// v2.3：跳转西洋曲谱子板块（v2.5.3：古琴弹西洋 → 西洋曲谱）
const goWestern = () => {
  router.push('/music/western')
}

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
    <!-- 五音 + 西洋曲谱六宫格（v2.5.3：西洋卡与五音卡同款外形） -->
    <section class="yin-grid">
      <div
        v-for="item in yinList"
        :key="item.key"
        class="yin-card"
        :class="{ 'yin-card--western': item.isWestern }"
        :style="{ '--card-color': item.color }"
        @click="item.isWestern ? goWestern() : goToDetail(item.key)"
      >
        <div class="yin-card__glyph">{{ item.name }}</div>
        <div class="yin-card__meta">
          <template v-if="item.isWestern">
            <span>中西合璧 · 古琴新声</span>
          </template>
          <template v-else>
            <span class="yin-card__element">{{ item.element }}</span>
            <span class="yin-card__divider">·</span>
            <span class="yin-card__organ">入{{ item.organ }}</span>
          </template>
        </div>
        <p class="yin-card__desc">{{ item.description }}</p>
        <div class="yin-card__enter">进入 →</div>
      </div>
    </section>

    <!-- 先展示可直接选择的曲库，再提供可选的 AI 辅助，不把 AI 表单当成必经入口。 -->
    <section class="ai-section">
      <div class="ai-section__inner">
        <div class="ai-section__copy">
          <h2 class="ai-section__title">不知道选哪首？</h2>
          <p class="ai-section__subtitle">也可以描述此刻状态，请 AI 给一个五音方向；不使用 AI 时，直接选上方曲库。</p>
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
    <section class="therapy-entry">
      <div class="therapy-entry__inner">
        <div>
          <h2 class="therapy-entry__title">🌿 身心调理</h2>
          <p class="therapy-entry__desc">
            说说此刻的身体或情绪，让静屿为你配一曲、一式八段锦、一枚香囊、一串手串和一份温和食疗。
          </p>
        </div>
        <router-link class="therapy-entry__btn" to="/music/therapy">去调理 →</router-link>
      </div>
    </section>
  </div>
</template>

<style scoped>
.music-list-view {
  max-width: 1200px;
  margin: 0 auto;
  padding: 32px 24px 80px;
}

/* 平板紧凑 */
@media (min-width: 769px) and (max-width: 1024px) {
  .music-list-view {
    padding: 28px 20px 72px;
  }
}

/* AI 推荐区 */
.ai-section {
  margin: 32px 0 48px;
}
.ai-section__inner {
  background: rgba(255, 255, 255, 0.6);
  backdrop-filter: blur(12px);
  border-radius: 24px;
  padding: 28px;
  box-shadow: 0 8px 32px rgba(180, 160, 140, 0.12);
  border: 1px solid rgba(255, 255, 255, 0.5);
}
.ai-section__title {
  font-family: var(--font-serif, serif);
  font-size: 22px;
  color: var(--color-text-primary, #5a4a3a);
  margin: 0 0 6px;
  font-weight: 500;
}
.ai-section__subtitle {
  font-size: 13px;
  color: var(--color-text-secondary, #8a7a6a);
  margin: 0 0 18px;
}
.ai-section__input-row {
  display: flex;
  gap: 10px;
}
.ai-section__input {
  flex: 1;
  background: rgba(255, 255, 255, 0.7);
  border: 1px solid rgba(200, 180, 160, 0.3);
  border-radius: 14px;
  padding: 12px 16px;
  font-size: 14px;
  color: var(--color-text-primary, #5a4a3a);
  outline: none;
  transition: border-color 0.2s;
  font-family: inherit;
}
.ai-section__input::placeholder {
  color: rgba(138, 122, 106, 0.6);
}
.ai-section__input:focus {
  border-color: rgba(180, 160, 140, 0.6);
}
.ai-section__btn {
  background: linear-gradient(135deg, #d4b8a0, #c5a890);
  color: #fff;
  border: none;
  border-radius: 14px;
  padding: 0 22px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: transform 0.2s, opacity 0.2s;
  font-family: inherit;
  white-space: nowrap;
}
.ai-section__btn:hover:not(:disabled) {
  transform: translateY(-1px);
}
.ai-section__btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

/* 身心调理入口 */
.therapy-entry {
  margin-top: 28px;
}
.therapy-entry__inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  background: linear-gradient(135deg, rgba(232, 213, 168, 0.35), rgba(168, 197, 160, 0.28));
  border: 1px solid rgba(255, 255, 255, 0.5);
  border-radius: 24px;
  padding: 24px 28px;
  backdrop-filter: blur(12px);
}
.therapy-entry__title {
  font-family: var(--font-serif, serif);
  font-size: 20px;
  color: var(--color-text-primary, #5a4a3a);
  margin: 0 0 6px;
}
.therapy-entry__desc {
  font-size: 13px;
  line-height: 1.7;
  color: var(--color-text-secondary, #8a7a6a);
  margin: 0;
}
.therapy-entry__btn {
  flex-shrink: 0;
  background: linear-gradient(135deg, #a8c5a0, #8fae88);
  color: #fff;
  text-decoration: none;
  border-radius: 999px;
  padding: 11px 20px;
  font-size: 14px;
  font-weight: 500;
}
@media (max-width: 768px) {
  .therapy-entry__inner {
    flex-direction: column;
    align-items: flex-start;
  }
}

/* 五音网格：桌面 6 列（五音 + 西洋曲谱），平板 3 列，移动 2 列 */
.yin-grid {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 20px;
}
@media (min-width: 769px) and (max-width: 1024px) {
  .yin-grid {
    grid-template-columns: repeat(3, 1fr);
  }
}
@media (max-width: 768px) {
  .yin-grid {
    grid-template-columns: repeat(2, 1fr);
    gap: 14px;
  }
}

.yin-card {
  position: relative;
  background: linear-gradient(160deg, var(--card-color), rgba(255, 255, 255, 0.65));
  border-radius: 28px;
  padding: 28px 20px;
  cursor: pointer;
  overflow: hidden;
  box-shadow: 0 10px 30px rgba(150, 130, 110, 0.15);
  transition: box-shadow 0.35s ease;
  border: 1px solid rgba(255, 255, 255, 0.4);
}
.yin-card::before {
  content: '';
  position: absolute;
  inset: 0;
  background: radial-gradient(circle at 30% 20%, rgba(255, 255, 255, 0.5), transparent 60%);
  pointer-events: none;
}
.yin-card:hover {
  transform: translateY(-6px);
  box-shadow: 0 16px 40px rgba(150, 130, 110, 0.22);
}
.yin-card__glyph {
  font-family: var(--font-serif, serif);
  font-size: 56px;
  color: rgba(90, 70, 50, 0.85);
  line-height: 1;
  margin-bottom: 16px;
  font-weight: 500;
  position: relative;
}
.yin-card__meta {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: rgba(90, 70, 50, 0.7);
  margin-bottom: 12px;
  position: relative;
}
.yin-card__divider {
  opacity: 0.5;
}
.yin-card__desc {
  font-size: 13px;
  line-height: 1.6;
  color: rgba(90, 70, 50, 0.75);
  margin: 0 0 18px;
  min-height: 42px;
  position: relative;
}
.yin-card__enter {
  font-size: 12px;
  color: rgba(90, 70, 50, 0.6);
  letter-spacing: 1px;
  position: relative;
}
/* 西洋曲谱卡：glyph 是乐谱 emoji，与五音汉字视觉对齐 */
.yin-card--western .yin-card__glyph {
  font-size: 48px;
  margin-bottom: 24px;
}

@media (max-width: 768px) {
  .yin-card__glyph {
    font-size: 44px;
  }
  .yin-card {
    padding: 22px 16px;
  }
  .music-list-view {
    padding: 20px 16px 60px;
  }
  .ai-section__inner {
    padding: 22px;
  }
  .ai-section__title {
    font-size: 18px;
  }
  .ai-section__input-row {
    flex-direction: column;
  }
  .ai-section__btn {
    padding: 12px;
  }
  .yin-card--western .yin-card__glyph {
    font-size: 38px;
    margin-bottom: 18px;
  }
}
</style>
