<script setup>
import { computed, onBeforeUnmount, onMounted, reactive } from 'vue'
import { useUserStore } from '@/stores/user'
import AppLayout from '@/components/AppLayout.vue'
import { useIslandTime } from '@/composables/useIslandTime'
import SealStamp from '@/components/SealStamp.vue'

const userStore = useUserStore()
const { phase } = useIslandTime()

// U4 · 潮汐过场：遮罩在页面切换的中点覆盖旧页、再从中心收回露出新页。
// 只覆盖主内容层（z-index 40），顶栏 z50/播放器 z70/抽屉 z60 不受影响。
const TIDE_HALF_MS = 360
const tide = reactive({ active: false, phase: 'idle', x: 0, y: 0, max: 0 })
const tideStyle = computed(() => ({
  '--tide-x': `${tide.x}px`,
  '--tide-y': `${tide.y}px`,
  '--tide-max': `${tide.max}px`,
}))
let lastPointer = null
let lastInput = 'pointer'
let leaveTimer = null
let enterTimer = null
let pendingLeaveDone = null
let pendingEnterDone = null

function prefersReducedMotion() {
  return typeof window !== 'undefined' &&
    typeof window.matchMedia === 'function' &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

function viewportOrigin() {
  const w = window.innerWidth || document.documentElement.clientWidth || 1024
  const h = window.innerHeight || document.documentElement.clientHeight || 768
  let x = w / 2
  let y = h / 2
  if (lastPointer && lastInput === 'pointer' && performance.now() - lastPointer.at < 800) {
    x = Math.max(0, Math.min(w, lastPointer.x))
    y = Math.max(0, Math.min(h, lastPointer.y))
  }
  lastPointer = null
  lastInput = 'keyboard'
  const max = Math.hypot(Math.max(x, w - x), Math.max(y, h - y)) + 32
  return { x, y, max }
}

function prepareTide() {
  const origin = viewportOrigin()
  tide.x = origin.x
  tide.y = origin.y
  tide.max = origin.max
  tide.phase = 'cover'
  tide.active = true
}

function focusNewHeading(el) {
  const heading = el && el.querySelector && el.querySelector('h1')
  if (!heading) return
  if (!heading.hasAttribute('tabindex')) heading.setAttribute('tabindex', '-1')
  heading.classList.add('tide-focus-heading')
  // preventScroll 保留路由自己的滚动恢复，避免焦点把页面拉回顶部。
  requestAnimationFrame(() => {
    // v2.8.1：若手机抽屉等 aria-modal 对话框已打开，不要把焦点抢回新页标题，
    // 否则会破坏模态焦点约束（潮汐过场期间点开「更多」时复现）。
    if (document.querySelector('[role="dialog"][aria-modal="true"]')) return
    heading.focus({ preventScroll: true })
  })
}

function clearPendingTransition() {
  if (leaveTimer) { clearTimeout(leaveTimer); leaveTimer = null }
  if (enterTimer) { clearTimeout(enterTimer); enterTimer = null }
  const leaveDone = pendingLeaveDone
  const enterDone = pendingEnterDone
  pendingLeaveDone = null
  pendingEnterDone = null
  if (leaveDone) leaveDone()
  if (enterDone) enterDone()
  tide.active = false
  tide.phase = 'idle'
}

function onLeave(el, done) {
  if (prefersReducedMotion()) {
    clearPendingTransition()
    tide.active = false
    tide.phase = 'idle'
    // 不在 leave 钩子内同步 done：让 Vue 完成当前帧的节点状态清理，
    // 否则 afterLeave 可能在旧节点 parentNode 已为空时触发。
    requestAnimationFrame(() => done())
    return
  }
  if (leaveTimer || enterTimer) clearPendingTransition()
  prepareTide()
  pendingLeaveDone = done
  leaveTimer = setTimeout(() => {
    leaveTimer = null
    pendingLeaveDone = null
    done()
  }, TIDE_HALF_MS)
}

function onEnter(el, done) {
  if (prefersReducedMotion()) {
    tide.active = false
    tide.phase = 'idle'
    focusNewHeading(el)
    requestAnimationFrame(() => done())
    return
  }
  if (enterTimer) clearPendingTransition()
  tide.phase = 'reveal'
  focusNewHeading(el)
  pendingEnterDone = done
  enterTimer = setTimeout(() => {
    enterTimer = null
    pendingEnterDone = null
    tide.active = false
    tide.phase = 'idle'
    done()
  }, TIDE_HALF_MS)
}

function recordPointer(event) {
  if (event.isPrimary === false || (event.button !== undefined && event.button !== 0)) return
  lastInput = 'pointer'
  lastPointer = { x: event.clientX, y: event.clientY, at: performance.now() }
}

function recordKeyboard(event) {
  if (event.metaKey || event.ctrlKey || event.altKey) return
  lastInput = 'keyboard'
}

const onBeforeRouteClear = () => {
  // 浏览器后退/前进没有页面内 pointerdown 时，使用视口中心作为落点。
  lastInput = 'keyboard'
}

onMounted(() => {
  // 启动时刷新用户信息（同步能量、登录态有效性）
  userStore.refreshUser()
  window.addEventListener('pointerdown', recordPointer, { capture: true, passive: true })
  window.addEventListener('keydown', recordKeyboard, { capture: true })
  window.addEventListener('popstate', onBeforeRouteClear)
})

onBeforeUnmount(() => {
  window.removeEventListener('pointerdown', recordPointer, { capture: true })
  window.removeEventListener('keydown', recordKeyboard, { capture: true })
  window.removeEventListener('popstate', onBeforeRouteClear)
  clearPendingTransition()
})
</script>

<template>
  <AppLayout :data-phase="phase">
    <router-view v-slot="{ Component }">
      <transition name="tide" mode="out-in" @leave="onLeave" @enter="onEnter">
        <component :is="Component" />
      </transition>
    </router-view>
    <div
      v-if="tide.active"
      class="tide-overlay"
      :class="`tide-overlay--${tide.phase}`"
      :style="tideStyle"
      aria-hidden="true"
    >
      <div class="tide-overlay__disc"></div>
      <div class="tide-overlay__ring tide-overlay__ring--one"></div>
      <div class="tide-overlay__ring tide-overlay__ring--two"></div>
      <div class="tide-overlay__ring tide-overlay__ring--three"></div>
    </div>
    <SealStamp />
  </AppLayout>
</template>

<style scoped>
/* 路由切换后为读屏/键盘定位 h1，但程序性聚焦不应给标题画绿色框；
   用户真正用 Tab 聚焦时仍由全局 :focus-visible 提供焦点提示。 */
:global(.tide-focus-heading:focus) { outline: none !important; box-shadow: none !important; }
.tide-overlay {
  position: fixed;
  inset: 0;
  z-index: 40;
  overflow: hidden;
  pointer-events: none;
}
.tide-overlay__disc {
  position: absolute;
  inset: 0;
  background: var(--color-bg-primary);
  clip-path: circle(0px at var(--tide-x) var(--tide-y));
  will-change: clip-path;
}
.tide-overlay--cover .tide-overlay__disc {
  animation: tide-cover calc(var(--dur-tide) / 2) var(--ease-tide) both;
}
.tide-overlay--reveal .tide-overlay__disc {
  animation: tide-reveal calc(var(--dur-tide) / 2) var(--ease-tide) both;
}
.tide-overlay__ring {
  position: absolute;
  left: var(--tide-x);
  top: var(--tide-y);
  width: 0;
  height: 0;
  border: 1px solid var(--color-border-strong);
  border-radius: 50%;
  transform: translate(-50%, -50%);
  opacity: 0;
  will-change: width, height, opacity;
}
.tide-overlay--cover .tide-overlay__ring--one { animation: tide-ring-cover calc(var(--dur-tide) / 2) var(--ease-tide) both; }
.tide-overlay--cover .tide-overlay__ring--two { animation: tide-ring-cover calc(var(--dur-tide) / 2) var(--ease-tide) 30ms both; border-color: var(--color-line); }
.tide-overlay--cover .tide-overlay__ring--three { animation: tide-ring-cover calc(var(--dur-tide) / 2) var(--ease-tide) 60ms both; border-color: var(--color-border); }
.tide-overlay--reveal .tide-overlay__ring--one { animation: tide-ring-reveal calc(var(--dur-tide) / 2) var(--ease-tide) both; }
.tide-overlay--reveal .tide-overlay__ring--two { animation: tide-ring-reveal calc(var(--dur-tide) / 2) var(--ease-tide) 30ms both; border-color: var(--color-line); }
.tide-overlay--reveal .tide-overlay__ring--three { animation: tide-ring-reveal calc(var(--dur-tide) / 2) var(--ease-tide) 60ms both; border-color: var(--color-border); }

@keyframes tide-cover {
  from { clip-path: circle(0px at var(--tide-x) var(--tide-y)); }
  to { clip-path: circle(var(--tide-max) at var(--tide-x) var(--tide-y)); }
}
@keyframes tide-reveal {
  from { clip-path: circle(var(--tide-max) at var(--tide-x) var(--tide-y)); }
  to { clip-path: circle(0px at var(--tide-x) var(--tide-y)); }
}
@keyframes tide-ring-cover {
  0% { width: 0; height: 0; opacity: 0.55; }
  80% { opacity: 0.28; }
  100% { width: calc(var(--tide-max) * 2); height: calc(var(--tide-max) * 2); opacity: 0; }
}
@keyframes tide-ring-reveal {
  0% { width: calc(var(--tide-max) * 2); height: calc(var(--tide-max) * 2); opacity: 0; }
  20% { opacity: 0.24; }
  100% { width: 0; height: 0; opacity: 0; }
}
@media (prefers-reduced-motion: reduce) {
  .tide-overlay { display: none; }
  .tide-overlay__disc,
  .tide-overlay__ring { animation: none !important; }
}
</style>
