<script setup>
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { usePlayerStore } from '@/stores/player'

const props = defineProps({ hidden: { type: Boolean, default: false } })
const router = useRouter()
const player = usePlayerStore()
const expanded = ref(false)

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
</script>

<template>
  <div v-if="player.current" class="global-player" role="region" aria-label="全站播放器">
    <div v-show="!props.hidden" class="global-player__bar">
      <button class="global-player__control" :aria-label="player.playing ? '暂停' : '播放'" @click="player.toggle()">
        {{ player.loading ? '…' : (player.playing ? '⏸' : '▶') }}
      </button>
      <button class="global-player__info" @click="openTrack">
        <span class="global-player__title">{{ player.current.title }}</span>
        <span class="global-player__status">{{ player.errorMessage || (player.playing ? '正在播放' : '已暂停') }}</span>
      </button>
      <div class="global-player__progress" @click="seek">
        <div class="global-player__progress-bar" :style="{ width: (player.progress * 100) + '%' }"></div>
      </div>
      <span class="global-player__time">{{ formatTime(player.currentTime) }} / {{ formatTime(player.duration) }}</span>
      <button class="global-player__control" aria-label="上一首" @click="player.prev()">⏮</button>
      <button class="global-player__control" aria-label="下一首" @click="player.next()">⏭</button>
      <button class="global-player__control" :aria-label="expanded ? '收起播放器控制' : '展开播放器控制'" :aria-expanded="expanded" @click="expanded = !expanded">⚙</button>
      <button class="global-player__control" aria-label="关闭播放器" @click="player.close()">×</button>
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
  position: fixed; z-index: 70; left: 50%; transform: translateX(-50%);
  bottom: 16px; width: min(920px, calc(100vw - 24px));
  background: rgba(249, 246, 240, .96); border: 1px solid var(--color-border);
  border-radius: 18px; box-shadow: 0 8px 28px rgba(61, 51, 39, .14);
  padding: 8px 12px; backdrop-filter: blur(16px);
}
.global-player__bar { display: flex; align-items: center; gap: 8px; }
.global-player__control { min-width: 36px; min-height: 36px; border: none; background: rgba(184,165,144,.14); border-radius: 50%; cursor: pointer; font-size: 16px; }
.global-player__info { flex: 1; min-width: 0; display: flex; flex-direction: column; align-items: flex-start; background: none; border: none; cursor: pointer; text-align: left; }
.global-player__title { max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--color-text-primary); font-size: 14px; }
.global-player__status { color: var(--color-text-muted); font-size: 11px; }
.global-player__progress { width: 90px; height: 4px; background: rgba(184,165,144,.25); border-radius: 4px; cursor: pointer; overflow: hidden; }
.global-player__progress-bar { height: 100%; background: var(--color-accent-dark); }
.global-player__time { font-size: 11px; color: var(--color-text-muted); white-space: nowrap; }
.global-player__panel { border-top: 1px solid var(--color-border); margin-top: 8px; padding-top: 8px; display: grid; gap: 8px; }
.global-player__row { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; font-size: 12px; color: var(--color-text-muted); }
.global-player__notice { font-size: 12px; color: var(--color-accent-dark); }
.global-player__toast { bottom: 76px; }
@media (max-width: 768px) {
  .global-player { bottom: calc(72px + env(safe-area-inset-bottom)); width: calc(100vw - 16px); padding: 6px 8px; }
  .global-player__progress, .global-player__time { display: none; }
  .global-player__control { min-width: 44px; min-height: 44px; }
}
</style>
