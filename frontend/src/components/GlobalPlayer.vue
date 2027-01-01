<script setup>
import { ref, computed, watch, nextTick, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import { usePlayerStore } from '@/stores/player'
import JyIcon from '@/components/icons/JyIcon.vue'

const props = defineProps({ hidden: { type: Boolean, default: false } })
const router = useRouter()
const player = usePlayerStore()
const expanded = ref(false)
const titleClipEl = ref(null)
const titleEl = ref(null)
const marqueeDistance = ref(0)

const measureTitle = () => {
  nextTick(() => {
    if (!titleClipEl.value || !titleEl.value) {
      marqueeDistance.value = 0
      return
    }
    marqueeDistance.value = Math.max(0, titleEl.value.scrollWidth - titleClipEl.value.clientWidth)
  })
}
watch(() => player.current?.title, measureTitle)
onMounted(() => {
  measureTitle()
  window.addEventListener('resize', measureTitle)
})
onBeforeUnmount(() => {
  window.removeEventListener('resize', measureTitle)
})

const formatTime = (sec) => {
  if (!sec || isNaN(sec)) return '00:00'
  return `${String(Math.floor(sec / 60)).padStart(2, '0')}:${String(Math.floor(sec % 60)).padStart(2, '0')}`
}
const message = computed(() => player.errorMessage || player.notice)
const modeLabel = computed(() => ({ order: '顺序', 'repeat-all': '循环', 'repeat-one': '单曲', shuffle: '随机' }[player.mode] || '顺序'))
const timerLabel = computed(() => {
  if (player.timerMode === 'off') return '定时关闭'
  if (player.timerMode === 'end') return '播完本首停止'
  const remain = player.timerRemaining || 0
  return `将在 ${formatTime(remain)} 后停止`
})
const openTrack = () => {
  if (!player.current) return
  if (player.current.category === 'western') router.push('/music/western')
  else router.push(`/music/${player.current.yin_type || 'gong'}`)
}
const seek = (event) => {
  const rect = event.currentTarget.getBoundingClientRect()
  player.seekRatio((event.clientX - rect.left) / rect.width)
}
const seekByKey = (event) => {
  const delta = { ArrowLeft: -0.05, ArrowRight: 0.05 }[event.key]
  if (delta === undefined) return
  event.preventDefault()
  player.seekRatio(Math.max(0, Math.min(1, player.progress + delta)))
}
</script>

<template>
  <div v-if="player.current" class="global-player" role="region" aria-label="全站播放器">
    <div v-show="!props.hidden" class="global-player__bar">
      <button class="global-player__control global-player__control--main" :aria-label="player.playing ? '暂停' : '播放'" @click="player.toggle()">
        <JyIcon :name="player.playing ? 'pause' : 'play'" :size="16" />
      </button>
      <button class="global-player__info" @click="openTrack">
        <span class="global-player__title-row">
          <span class="global-player__pulse" :class="{ 'is-playing': player.playing }" aria-hidden="true">
            <i></i><i></i><i></i>
          </span>
          <span class="global-player__title-clip" ref="titleClipEl">
            <span
              class="global-player__title"
              :class="{ 'is-marquee': marqueeDistance > 0 }"
              :style="{ '--marquee-distance': `${marqueeDistance}px` }"
              ref="titleEl"
            >{{ player.current.title }}</span>
          </span>
        </span>
        <span class="global-player__status">{{ player.errorMessage || (player.playing ? '正在播放' : '已暂停') }}</span>
      </button>
      <div class="global-player__progress" role="slider" tabindex="0" aria-label="播放进度"
        aria-valuemin="0" aria-valuemax="100" :aria-valuenow="Math.round(player.progress * 100)"
        @click="seek" @keydown="seekByKey">
        <div class="global-player__progress-bar" :style="{ width: (player.progress * 100) + '%' }"></div>
      </div>
      <span class="global-player__time">{{ formatTime(player.currentTime) }} / {{ formatTime(player.duration) }}</span>
      <button class="global-player__control global-player__control--skip" aria-label="上一首" @click="player.prev()"><JyIcon name="previous" :size="20" /></button>
      <button class="global-player__control global-player__control--skip" aria-label="下一首" @click="player.next()"><JyIcon name="next" :size="20" /></button>
      <button class="global-player__control global-player__control--quiet" :aria-label="expanded ? '收起播放器控制' : '展开播放器控制'" :aria-expanded="expanded" @click="expanded = !expanded"><JyIcon name="more" :size="19" /></button>
      <button class="global-player__control global-player__control--quiet" aria-label="关闭播放器" @click="player.close()"><JyIcon name="close" :size="19" /></button>
    </div>
    <div v-if="expanded && !props.hidden" class="global-player__panel">
      <div class="global-player__row">
        <button class="btn btn--ghost" @click="player.cycleMode()">播放模式：{{ modeLabel }}</button>
        <button class="btn btn--ghost" @click="player.setTimer('off')">关闭定时</button>
        <button class="btn btn--ghost" @click="player.setTimer('15')">15 分钟</button>
        <button class="btn btn--ghost" @click="player.setTimer('30')">30 分钟</button>
        <button class="btn btn--ghost" @click="player.setTimer('60')">60 分钟</button>
        <button class="btn btn--ghost" @click="player.setTimer('end')">播完当前曲目</button>
      </div>
      <div class="global-player__row">
        <span>{{ timerLabel }}</span>
        <button class="btn btn--ghost" @click="player.toggleFavorite()">{{ player.isFavorite(player.current) ? '★ 已收藏' : '☆ 收藏' }}</button>
        <label>音量 <input type="range" min="0" max="1" step="0.01" :value="player.volume" @input="player.setVolume(parseFloat($event.target.value))"></label>
      </div>
      <div v-if="player.notice && !player.errorMessage" class="global-player__notice">{{ player.notice }}</div>
    </div>
    <div v-if="message" class="toast global-player__toast" role="status">{{ message }}</div>
  </div>
</template>

<style scoped>
.global-player {
  position: fixed;
  z-index: 70;
  left: 50%;
  transform: translateX(-50%);
  bottom: 18px;
  width: min(880px, calc(100vw - 24px));
  background: rgba(255, 252, 246, 0.92);
  border: 1px solid var(--color-border-strong);
  border-radius: 26px;
  box-shadow: 0 24px 60px -26px rgba(20, 28, 20, 0.55), inset 0 1px 0 rgba(255, 255, 255, 0.7);
  padding: 10px 16px;
  backdrop-filter: blur(20px) saturate(125%);
  -webkit-backdrop-filter: blur(20px) saturate(125%);
}
.global-player__bar { display: flex; align-items: center; gap: 8px; }
.global-player__control {
  min-width: 44px;
  min-height: 44px;
  display: inline-grid;
  place-items: center;
  border: none;
  background: transparent;
  border-radius: 50%;
  cursor: pointer;
  color: var(--color-text-secondary);
  font-family: var(--font-latin);
  font-size: 18px;
  line-height: 1;
  transition: background 0.25s var(--ease-soft), color 0.25s var(--ease-soft), transform 0.25s var(--ease-soft);
}
.global-player__control:hover { background: var(--color-accent-soft); color: var(--color-accent-dark); }
.global-player__control--main {
  min-width: 44px;
  min-height: 44px;
  flex: 0 0 44px;
  background: var(--color-accent);
  color: #F7F3E9;
  font-family: var(--font-sans);
  font-size: 15px;
  box-shadow: 0 8px 18px -10px rgba(28, 56, 40, 0.8);
}
.global-player__control--main:hover { background: var(--color-accent-dark); color: #F7F3E9; transform: scale(1.03); }
.global-player__control--skip { font-size: 26px; font-family: var(--font-latin); padding-bottom: 3px; }
.global-player__control--quiet { font-size: 19px; color: var(--color-text-muted); }
.global-player__info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  background: none;
  border: none;
  cursor: pointer;
  text-align: left;
  padding: 2px 8px;
}
.global-player__title-row {
  display: flex;
  align-items: center;
  gap: 6px;
  width: 100%;
  min-width: 0;
  max-width: 100%;
}
.global-player__pulse {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 2px;
  width: 10px;
  height: 14px;
  flex: 0 0 10px;
}
.global-player__pulse i {
  display: block;
  width: 2px;
  height: 8px;
  border-radius: 2px;
  background: var(--color-accent);
  transform-origin: center;
}
.global-player__pulse i:nth-child(2) { height: 12px; }
.global-player__pulse i:nth-child(3) { height: 6px; }
.global-player__pulse.is-playing i:nth-child(1) { animation: player-pulse 0.9s ease-in-out -0.2s infinite; }
.global-player__pulse.is-playing i:nth-child(2) { animation: player-pulse 0.8s ease-in-out -0.1s infinite; }
.global-player__pulse.is-playing i:nth-child(3) { animation: player-pulse 1s ease-in-out infinite; }
.global-player__title-clip {
  display: block;
  flex: 1;
  min-width: 0;
  overflow: hidden;
}
.global-player__title {
  display: block;
  width: max-content;
  max-width: none;
  overflow: visible;
  text-overflow: clip;
  white-space: nowrap;
  color: var(--color-text-primary);
  font-family: var(--font-serif);
  font-size: 15px;
  font-weight: 600;
  letter-spacing: 0.06em;
}
.global-player__title.is-marquee {
  animation: global-player-marquee 12s ease-in-out infinite alternate;
}
.global-player__status { color: var(--color-text-muted); font-size: 10.5px; letter-spacing: 0.08em; }
.global-player__progress {
  width: 120px;
  height: 3px;
  background: rgba(80, 74, 56, 0.15);
  border-radius: 4px;
  cursor: pointer;
  overflow: hidden;
}
.global-player__progress-bar { height: 100%; background: var(--color-accent); transition: width 0.2s linear; }
.global-player__time {
  font-family: var(--font-latin);
  font-variant-numeric: tabular-nums;
  font-size: 11px;
  color: var(--color-text-muted);
  white-space: nowrap;
  padding: 0 4px;
}
.global-player__panel {
  border-top: 1px solid var(--color-border);
  margin-top: 10px;
  padding-top: 12px;
  display: grid;
  gap: 10px;
}
.global-player__row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; font-size: 12px; color: var(--color-text-muted); }
.global-player__row .btn { padding: 7px 12px; min-height: 44px; font-size: 12px; }
.global-player__notice { font-size: 12px; color: var(--color-accent-dark); }
.global-player__toast { bottom: 88px; }
@media (max-width: 768px) {
  .global-player {
    bottom: calc(90px + env(safe-area-inset-bottom));
    width: calc(100vw - 20px);
    padding: 8px 10px;
    border-radius: 22px;
  }
  .global-player__progress,
  .global-player__time { display: none; }
  .global-player__control { min-width: 44px; min-height: 44px; }
  .global-player__control--main { min-width: 44px; min-height: 44px; }
  .global-player__info { padding: 2px 4px; }
  .global-player__title { font-size: 14px; }
  .global-player__toast { bottom: 154px; }
}
.global-player__control:focus-visible,
.global-player__info:focus-visible { outline: 2px solid var(--color-accent); outline-offset: 2px; }
@keyframes player-pulse {
  0%, 100% { transform: scaleY(0.4); opacity: 0.55; }
  50% { transform: scaleY(1); opacity: 1; }
}
@keyframes global-player-marquee {
  0%, 12% { transform: translateX(0); }
  88%, 100% { transform: translateX(calc(-1 * var(--marquee-distance, 0px))); }
}
@media (prefers-reduced-motion: reduce) {
  .global-player__pulse.is-playing i { animation: none; }
  .global-player__title.is-marquee { animation: none; }
}
</style>
