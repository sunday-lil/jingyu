<script setup>
import { ref, computed, onBeforeUnmount, onMounted, watch, nextTick } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { usePlayerStore } from '@/stores/player'
import AmbientBackground from '@/components/AmbientBackground.vue'
import EmojiIcon from '@/components/EmojiIcon.vue'
import GlobalPlayer from '@/components/GlobalPlayer.vue'
import api from '@/api'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()
const player = usePlayerStore()
watch(() => userStore.userId, (uid) => player.setOwner(uid), { immediate: true })
const writingFocus = ref(false)
const hidePlayerVisual = computed(() => route.name === 'diary-write' && writingFocus.value)
const reservePlayerSpace = computed(() => !!player.current && !hidePlayerVisual.value)

// 移动端「更多」抽屉
const mobileMenuOpen = ref(false)
const moreButtonEl = ref(null)
const drawerCloseEl = ref(null)
const drawerEl = ref(null)

// v2.3：通知未读数（登录后定时拉取）
const unreadCount = ref(0)
let notifTimer = null
let unreadSeq = 0
const fetchUnread = async () => {
  const uid = userStore.userId
  if (!uid) { unreadCount.value = 0; return }
  if (typeof document !== 'undefined' && document.hidden) return
  const seq = ++unreadSeq
  try {
    const res = await api.get('/notifications/unread')
    if (seq === unreadSeq && userStore.userId === uid) unreadCount.value = res?.unread || 0
  } catch {
    if (seq === unreadSeq && userStore.userId === uid) unreadCount.value = 0
  }
}
// 账号切换时先清掉旧账号的未读数，再加载新账号；旧请求返回也不能覆盖。
watch(() => userStore.userId, (uid) => {
  unreadSeq += 1
  unreadCount.value = 0
  if (uid) fetchUnread()
})
onMounted(() => {
  fetchUnread()
  notifTimer = setInterval(() => { if (!document.hidden) fetchUnread() }, 60_000)
  document.addEventListener('focusin', onFocusIn, true)
  document.addEventListener('focusout', onFocusOut, true)
  document.addEventListener('visibilitychange', onPlayerVisibilityChange)
  document.addEventListener('visibilitychange', onVisibilityChange)
  window.addEventListener('notifications-changed', onNotificationsChanged)
})
onBeforeUnmount(() => {
  if (notifTimer) clearInterval(notifTimer)
  document.removeEventListener('focusin', onFocusIn, true)
  document.removeEventListener('focusout', onFocusOut, true)
  document.removeEventListener('visibilitychange', onPlayerVisibilityChange)
  document.removeEventListener('visibilitychange', onVisibilityChange)
  window.removeEventListener('notifications-changed', onNotificationsChanged)
})

function onPlayerVisibilityChange() {
  if (!document.hidden) player.handleVisibilityChange()
}

function onVisibilityChange() {
  if (!document.hidden) fetchUnread()
}

function onNotificationsChanged(event) {
  if (typeof event?.detail?.unread === 'number') {
    unreadSeq += 1
    unreadCount.value = event.detail.unread
  } else {
    fetchUnread()
  }
}

// 导航项（v2.3：四字文艺命名 + 岛屿图标 + 商店/Profile 入口）
// v2.4.2：静屿 🏝️ → 🌊；花坊 → 落叶花坊
// v2.5.3：漂流日记 → 日记海岸；情绪日历 🌙 → 🗓
// 入口按 route name 声明，避免用数组下标维护导航。
const navItems = [
  { name: 'home', label: '静屿', short: '静屿', tab: '首页', path: '/', icon: '🌊' },
  { name: 'music-list', label: '琴音疗心', short: '琴音', tab: '听曲', path: '/music', icon: '🎵' },
  { name: 'diary-list', label: '日记海岸', short: '日记', tab: '日记', path: '/diary', icon: '📖' },
  { name: 'calendar', label: '情绪日历', short: '日历', tab: '心情', path: '/calendar', icon: '🗓' },
  { name: 'music-therapy', label: '身心调理', short: '调理', tab: '调理', path: '/music/therapy', icon: '🌿' },
  { name: 'shop', label: '落叶花坊', short: '花坊', tab: '花坊', path: '/shop', icon: '🍂' },
  { name: 'garden', label: '屿上花田', short: '花田', tab: '花田', path: '/garden', icon: '🌸' },
  { name: 'profile', label: '我的', short: '我的', tab: '我的', path: '/profile', icon: '👤' },
]
const navByName = Object.fromEntries(navItems.map((item) => [item.name, item]))
const navByNames = (names) => names.map((name) => navByName[name]).filter(Boolean)

// 当前激活的导航项；子页面映射到父级，避免 /diary/write 等子路由没有高亮
const NAV_ALIASES = {
  'diary-write': 'diary-list',
  'diary-pick': 'diary-list',
  'diary-capsule': 'diary-list',
  'diary-trash': 'diary-list',
  'music-western': 'music-list',
  'music-detail': 'music-list',
}
const activeNav = computed(() => NAV_ALIASES[route.name] || route.name)

// 全屏布局：移动端不显示底部 tabbar + 不应用 padding（聊天页等全屏场景）
const isFullscreen = computed(() => !!route.meta?.fullscreen)

// 移动底栏顺序固定：首页｜听曲｜日记｜心情｜更多。
// 「更多」不是假路由；低频目的地放进抽屉，个人与通知仍可直接到达。
const tabbarFixed = computed(() => navByNames(['home', 'music-list', 'diary-list', 'calendar']))
const tabbarMore = computed(() => navByNames(['profile', 'garden', 'shop', 'music-therapy']))
const isMoreActive = computed(() => tabbarMore.value.some((item) => item.name === activeNav.value))

// 路由变化时关闭抽屉
watch(() => route.fullPath, () => {
  closeMoreMenu(false)
  writingFocus.value = false
})

function setWritingFocus(target) {
  if (route.name !== 'diary-write') return
  writingFocus.value = !!target && (
    target.matches?.('textarea, input, [contenteditable="true"]')
    || target.closest?.('[contenteditable="true"]')
  )
}
function onFocusIn(event) { setWritingFocus(event.target) }
function onFocusOut() { setTimeout(() => setWritingFocus(document.activeElement), 0) }

// 锁定背景滚动（抽屉打开时）
const toggleBodyScroll = (lock) => {
  if (typeof document === 'undefined') return
  document.body.style.overflow = lock ? 'hidden' : ''
}

async function handleLogout() {
  await userStore.logout()
  router.push('/')
}

async function toggleMoreMenu() {
  if (mobileMenuOpen.value) {
    closeMoreMenu()
    return
  }
  mobileMenuOpen.value = true
  toggleBodyScroll(true)
  await nextTick()
  drawerCloseEl.value?.focus()
}

function closeMoreMenu(restoreFocus = true) {
  if (!mobileMenuOpen.value) return
  mobileMenuOpen.value = false
  toggleBodyScroll(false)
  if (restoreFocus) nextTick(() => moreButtonEl.value?.focus())
}

function onGlobalKeydown(event) {
  if (!mobileMenuOpen.value) return
  if (event.key === 'Escape') {
    event.preventDefault()
    closeMoreMenu()
    return
  }
  if (event.key === 'Tab' && drawerEl.value) {
    const focusable = Array.from(drawerEl.value.querySelectorAll(
      'a[href], button:not([disabled]), [tabindex]:not([tabindex="-1"])'
    ))
    if (!focusable.length) return
    const first = focusable[0]
    const last = focusable[focusable.length - 1]
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault()
      last.focus()
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault()
      first.focus()
    }
  }
}

onBeforeUnmount(() => {
  toggleBodyScroll(false)
})
onMounted(() => {
  window.addEventListener('keydown', onGlobalKeydown)
})
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onGlobalKeydown)
})
</script>

<template>
  <div class="app-shell" :class="{ 'app-shell--fullscreen': isFullscreen }">
    <!-- 全局治愈系氛围背景（CSS 雾气 + Canvas2D 光点 + Three.js 粒子层渐进增强） -->
    <AmbientBackground />

    <!-- ── 桌面端（≥1025px）顶部完整导航 ── -->
    <header class="desktop-nav safe-top">
      <div class="nav-inner nav-inner--desktop">
        <router-link to="/" class="nav-brand" :class="{ 'is-active': activeNav === 'home' }" :aria-current="activeNav === 'home' ? 'page' : undefined">
          <EmojiIcon emoji="🌊" class="nav-brand__icon" />
          <span class="nav-brand__name">静屿</span>
        </router-link>

        <nav class="nav-links">
          <router-link
            v-for="item in navItems.slice(1)"
            :key="item.name"
            :to="item.path"
            class="nav-link"
            :class="{ 'is-active': activeNav === item.name }"
          >
            <EmojiIcon :emoji="item.icon" class="nav-link__icon" />
            <span class="nav-link__label">{{ item.label }}</span>
          </router-link>
        </nav>

        <div class="nav-user">
          <template v-if="userStore.isLoggedIn">
            <button
              class="nav-bell"
              @click="router.push('/notifications')"
              :title="`未读通知 ${unreadCount} 条`"
              aria-label="通知"
            >
              <EmojiIcon emoji="🔔" /><span v-if="unreadCount > 0" class="nav-bell__badge">{{ unreadCount > 99 ? '99+' : unreadCount }}</span>
            </button>
            <div class="nav-energy" :title="`露水: ${userStore.energy}`">
              <EmojiIcon emoji="💧" class="nav-energy__icon" />
              <span class="nav-energy__num">{{ userStore.energy }}</span>
            </div>
            <button class="nav-user__btn" @click="handleLogout">离开</button>
          </template>
          <template v-else>
            <router-link to="/login" class="btn btn--ghost nav-user__login">登录</router-link>
          </template>
        </div>
      </div>
    </header>

    <!-- ── 平板（769-1024px）紧凑顶部导航 ── -->
    <header class="tablet-nav safe-top">
      <div class="nav-inner nav-inner--tablet">
        <router-link to="/" class="nav-brand" :class="{ 'is-active': activeNav === 'home' }" :aria-current="activeNav === 'home' ? 'page' : undefined">
          <EmojiIcon emoji="🌊" class="nav-brand__icon" />
          <span class="nav-brand__name">静屿</span>
        </router-link>

        <nav class="nav-links nav-links--compact">
          <router-link
            v-for="item in navItems.slice(1)"
            :key="item.name"
            :to="item.path"
            class="nav-link nav-link--compact"
            :class="{ 'is-active': activeNav === item.name }"
            :title="item.label"
          >
            <EmojiIcon :emoji="item.icon" class="nav-link__icon" />
            <span class="nav-link__label--compact">{{ item.short || item.label }}</span>
          </router-link>
        </nav>

        <div class="nav-user">
          <template v-if="userStore.isLoggedIn">
            <button
              class="nav-bell"
              @click="router.push('/notifications')"
              :title="`未读通知 ${unreadCount} 条`"
              aria-label="通知"
            >
              <EmojiIcon emoji="🔔" /><span v-if="unreadCount > 0" class="nav-bell__badge">{{ unreadCount > 99 ? '99+' : unreadCount }}</span>
            </button>
            <div class="nav-energy" :title="`露水: ${userStore.energy}`">
              <EmojiIcon emoji="💧" class="nav-energy__icon" />
              <span class="nav-energy__num">{{ userStore.energy }}</span>
            </div>
            <button class="nav-user__btn nav-user__btn--compact" @click="handleLogout">离开</button>
          </template>
          <template v-else>
            <router-link to="/login" class="btn btn--ghost nav-user__login">登录</router-link>
          </template>
        </div>
      </div>
    </header>

    <!-- ── 移动端（≤768px）顶部精简状态栏（fullscreen 模式隐藏） ── -->
    <header v-if="!isFullscreen" class="mobile-topbar safe-top">
      <router-link to="/" class="mobile-topbar__brand">
        <EmojiIcon emoji="🏝️" class="mobile-topbar__icon" />
        <span class="mobile-topbar__name">静屿</span>
      </router-link>
      <div class="mobile-topbar__right">
        <template v-if="userStore.isLoggedIn">
          <button
            class="mobile-topbar__bell"
            @click="router.push('/notifications')"
            aria-label="通知"
          >
            <EmojiIcon emoji="🔔" /><span v-if="unreadCount > 0" class="mobile-topbar__bell-badge">{{ unreadCount > 99 ? '99+' : unreadCount }}</span>
          </button>
          <div class="mobile-topbar__energy">
            <EmojiIcon emoji="💧" />
            <span>{{ userStore.energy }}</span>
          </div>
          <button class="mobile-topbar__logout" @click="handleLogout">离开</button>
        </template>
        <template v-else>
          <router-link to="/login" class="mobile-topbar__login">登录</router-link>
        </template>
        <button
          v-if="hidePlayerVisual && player.current"
          class="mobile-topbar__sound"
          :aria-label="player.playing ? '暂停音乐' : '继续音乐'"
          @click="player.toggle()"
        >{{ player.playing ? '⏸' : '▶' }} {{ player.current.title }}</button>
      </div>
    </header>

    <!-- 主内容区 -->
    <main class="main-content" :class="{ 'main-content--fullscreen': isFullscreen, 'main-content--player': reservePlayerSpace }">
      <slot />
    </main>

    <!-- ── 移动端底部 Tabbar：首页｜听曲｜日记｜心情｜更多 ── -->
    <nav v-if="!isFullscreen" class="mobile-tabbar" :class="{ 'mobile-tabbar--shifted': mobileMenuOpen }" aria-label="主要导航">
      <router-link
        v-for="item in tabbarFixed"
        :key="item.name"
        :to="item.path"
        class="tabbar-item"
        :class="{ 'is-active': activeNav === item.name }"
        :aria-current="activeNav === item.name ? 'page' : undefined"
      >
        <EmojiIcon :emoji="item.icon" class="tabbar-item__icon" />
        <span class="tabbar-item__label">{{ item.tab }}</span>
      </router-link>

      <!-- 「更多」是按钮不是假路由 -->
      <button
        ref="moreButtonEl"
        class="tabbar-item tabbar-more"
        :class="{ 'is-active': mobileMenuOpen || isMoreActive }"
        @click="toggleMoreMenu"
        aria-label="更多目的地"
        aria-haspopup="dialog"
        aria-controls="mobile-more-drawer"
        :aria-expanded="mobileMenuOpen"
      >
        <span class="tabbar-item__icon" :class="{ 'tabbar-more__icon--rotated': mobileMenuOpen }">✦</span>
        <span class="tabbar-item__label">更多</span>
      </button>
    </nav>

    <!-- 「更多」抽屉（覆盖式） -->
    <Transition name="drawer">
      <div v-if="mobileMenuOpen" class="mobile-drawer-mask" @click="closeMoreMenu()">
        <nav
          ref="drawerEl"
          id="mobile-more-drawer"
          class="mobile-drawer"
          role="dialog"
          aria-modal="true"
          aria-labelledby="mobile-more-title"
          @click.stop
        >
          <div class="mobile-drawer__header">
            <span id="mobile-more-title">更多目的地</span>
            <button ref="drawerCloseEl" class="mobile-drawer__close" @click="closeMoreMenu()" aria-label="关闭更多目的地">×</button>
          </div>
          <div class="mobile-drawer__grid">
            <router-link
              v-for="item in tabbarMore"
              :key="item.name"
              :to="item.path"
              class="mobile-drawer__item"
              :class="{ 'is-active': activeNav === item.name }"
              :aria-current="activeNav === item.name ? 'page' : undefined"
              @click="closeMoreMenu(false)"
            >
              <EmojiIcon :emoji="item.icon" class="mobile-drawer__icon" />
              <span class="mobile-drawer__label">{{ item.label }}</span>
            </router-link>
          </div>
        </nav>
      </div>
    </Transition>

    <GlobalPlayer :hidden="hidePlayerVisual" />
  </div>
</template>

<style scoped>
.app-shell {
  min-height: 100vh;
  min-height: 100dvh;  /* iOS 16+ Safari 底部地址栏出现/消失时视口自动适配 */
  display: flex;
  flex-direction: column;
}

/* ════════════════════════════════════════
 * 桌面端（≥1025px）：完整顶部导航
 * ════════════════════════════════════════ */
.desktop-nav { display: none; }
.tablet-nav { display: none; }
.mobile-topbar { display: none; }
.mobile-tabbar { display: none; }

@media (min-width: 1025px) {
  .desktop-nav {
    display: block;
    position: sticky;
    top: 0;
    z-index: 50;
    background: rgba(249, 246, 240, 0.85);
    backdrop-filter: blur(20px);
    border-bottom: 1px solid var(--color-border);
  }
}

.nav-inner {
  max-width: 1200px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
}
.nav-inner--desktop { padding: 14px 32px; }
.nav-inner--tablet { padding: 10px 20px; gap: 16px; }

.nav-brand {
  display: flex;
  align-items: center;
  gap: 8px;
  font-family: var(--font-serif);
  font-size: 20px;
  font-weight: 500;
  color: var(--color-text-primary);
  letter-spacing: 0.1em;
  flex-shrink: 0;
}
.nav-brand__icon { font-size: 22px; }
.nav-brand.is-active { color: var(--color-accent-dark); }

.nav-links {
  display: flex;
  gap: 4px;
  flex: 1;
  justify-content: center;
}
.nav-links--compact { gap: 2px; justify-content: center; }

.nav-link {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 14px;
  border-radius: var(--radius-md);
  color: var(--color-text-secondary);
  font-size: 14px;
  transition: all 0.3s var(--ease-soft);
  white-space: nowrap;
}
.nav-link:hover {
  background: rgba(255, 255, 255, 0.6);
  color: var(--color-text-primary);
}
.nav-link.is-active {
  background: rgba(184, 165, 144, 0.15);
  color: var(--color-accent-dark);
}
.nav-link__icon { font-size: 16px; }

/* 平板紧凑：图标 + 极短标签，避免 7 项塞不下 */
.nav-link--compact {
  flex-direction: column;
  gap: 2px;
  padding: 6px 8px;
  font-size: 11px;
}
.nav-link--compact .nav-link__icon { font-size: 18px; }
.nav-link__label--compact { font-size: 11px; letter-spacing: 0.05em; }

.nav-user {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-shrink: 0;
}

.nav-energy {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  border-radius: var(--radius-full, 999px);
  background: rgba(168, 197, 160, 0.15);
  font-size: 14px;
  color: var(--color-text-secondary);
}
.nav-energy__icon { font-size: 14px; }

/* 通知铃铛 */
.nav-bell {
  position: relative;
  background: rgba(255, 255, 255, 0.5);
  border: 1px solid rgba(200, 180, 160, 0.25);
  width: 36px;
  height: 36px;
  border-radius: 50%;
  font-size: 16px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.25s var(--ease-soft);
  flex-shrink: 0;
}
.nav-bell:hover {
  background: rgba(255, 255, 255, 0.85);
  transform: translateY(-1px);
}
.nav-bell__badge {
  position: absolute;
  top: -2px;
  right: -2px;
  min-width: 18px;
  height: 18px;
  padding: 0 5px;
  border-radius: 9px;
  background: #E89A9A;
  color: #fff;
  font-size: 10px;
  font-weight: 500;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 2px 6px rgba(232, 154, 154, 0.4);
}

.nav-user__btn {
  padding: 6px 14px;
  border-radius: var(--radius-full, 999px);
  background: rgba(255, 255, 255, 0.5);
  color: var(--color-text-muted);
  font-size: 13px;
  transition: all 0.3s;
}
.nav-user__btn:hover {
  background: rgba(255, 255, 255, 0.8);
  color: var(--color-text-primary);
}
.nav-user__btn--compact { padding: 5px 10px; font-size: 12px; }

/* ════════════════════════════════════════
 * 平板（769-1024px）：紧凑顶部导航
 * ════════════════════════════════════════ */
@media (min-width: 769px) and (max-width: 1024px) {
  .tablet-nav {
    display: block;
    position: sticky;
    top: 0;
    z-index: 50;
    background: rgba(249, 246, 240, 0.85);
    backdrop-filter: blur(20px);
    border-bottom: 1px solid var(--color-border);
  }
}

/* ════════════════════════════════════════
 * 主内容区
 * ════════════════════════════════════════ */
.main-content {
  flex: 1;
  width: 100%;
}

/* 桌面：减去顶部导航高度（约 64px） */
@media (min-width: 1025px) {
  .main-content {
    min-height: calc(100dvh - 64px);
  }
}

/* 平板：减去顶部紧凑导航高度（约 56px） */
@media (min-width: 769px) and (max-width: 1024px) {
  .main-content {
    min-height: calc(100dvh - 56px);
  }
}

/* 移动端：减去顶部 topbar（约 48px）+ 底部 tabbar（72px + safe-area） */
@media (max-width: 768px) {
  .main-content {
    min-height: calc(100dvh - 48px - 72px - env(safe-area-inset-bottom));
    padding-top: 48px;       /* 顶部 topbar 占位 */
    padding-bottom: calc(72px + env(safe-area-inset-bottom));  /* 底部 tabbar 占位 */
  }
  /* fullscreen 模式（如全屏阅读页）：不显示 topbar / tabbar，main 占满视口 */
  .main-content--fullscreen {
    min-height: 100dvh;
    padding-top: 0;
    padding-bottom: 0;
  }
  .main-content--player:not(.main-content--fullscreen) {
    padding-bottom: calc(136px + env(safe-area-inset-bottom));
  }
  .mobile-topbar__sound {
    max-width: 148px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
    border: 1px solid var(--color-border); border-radius: 999px;
    min-height: 36px; padding: 0 8px; background: rgba(255,255,255,.7);
    color: var(--color-text-primary); font-size: 11px;
  }
}

@media (min-width: 769px) {
  .main-content--player:not(.main-content--fullscreen) { padding-bottom: 82px; }
}

/* ════════════════════════════════════════
 * 移动端（≤768px）：顶部精简状态栏 + 底部 Tabbar
 * ════════════════════════════════════════ */
@media (max-width: 768px) {
  .mobile-topbar {
    display: flex;
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    z-index: 50;
    height: 48px;
    padding: 0 16px;
    padding-top: env(safe-area-inset-top);  /* iPhone 刘海 / 灵动岛 */
    align-items: center;
    justify-content: space-between;
    background: rgba(249, 246, 240, 0.9);
    backdrop-filter: blur(16px);
    border-bottom: 1px solid var(--color-border);
  }
  .mobile-topbar__brand {
    display: flex;
    align-items: center;
    gap: 6px;
    font-family: var(--font-serif);
    font-size: 16px;
    color: var(--color-text-primary);
    letter-spacing: 0.1em;
  }
  .mobile-topbar__icon { font-size: 18px; }
  .mobile-topbar__right {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .mobile-topbar__energy {
    display: flex;
    align-items: center;
    gap: 4px;
    padding: 4px 10px;
    border-radius: var(--radius-full, 999px);
    background: rgba(168, 197, 160, 0.18);
    font-size: 12px;
    color: var(--color-text-secondary);
  }
  .mobile-topbar__bell {
    position: relative;
    background: rgba(255, 255, 255, 0.5);
    border: none;
    width: 30px;
    height: 30px;
    border-radius: 50%;
    font-size: 14px;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
  }
  .mobile-topbar__bell-badge {
    position: absolute;
    top: -1px;
    right: -1px;
    min-width: 15px;
    height: 15px;
    padding: 0 3px;
    border-radius: 8px;
    background: #E89A9A;
    color: #fff;
    font-size: 9px;
    font-weight: 500;
    display: flex;
    align-items: center;
    justify-content: center;
  }
  .mobile-topbar__logout,
  .mobile-topbar__login {
    padding: 4px 10px;
    border-radius: var(--radius-full, 999px);
    background: rgba(255, 255, 255, 0.5);
    color: var(--color-text-muted);
    font-size: 12px;
  }

  /* 底部 tabbar：4 个固定 + 1 个「更多」 */
  .mobile-tabbar {
    display: flex;
    position: fixed;
    bottom: 0;
    left: 0;
    right: 0;
    z-index: 50;
    background: rgba(249, 246, 240, 0.95);
    backdrop-filter: blur(20px);
    border-top: 1px solid var(--color-border);
    /* iPhone home indicator 避让 */
    padding: 6px 4px calc(6px + env(safe-area-inset-bottom));
    justify-content: space-around;
    align-items: stretch;
    transition: transform 0.3s var(--ease-soft);
  }
  /* 抽屉打开时 tabbar 略微下沉，让位给抽屉 */
  .mobile-tabbar--shifted {
    transform: translateY(8px);
  }

  .tabbar-item {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 2px;
    padding: 6px 8px;
    border-radius: var(--radius-md);
    color: var(--color-text-muted);
    font-size: 10px;
    transition: all 0.3s var(--ease-soft);
    flex: 1;
    min-width: 0;
    background: none;
    border: none;
    cursor: pointer;
  }
  .tabbar-item.is-active {
    color: var(--color-accent-dark);
  }
  .tabbar-item__icon {
    font-size: 20px;
    line-height: 1;
    transition: transform 0.3s var(--ease-soft);
  }
  .tabbar-more__icon--rotated {
    transform: rotate(135deg);
  }
  .tabbar-more.is-active {
    background: rgba(184, 165, 144, 0.15);
    color: var(--color-accent-dark);
  }

  /* 「更多」抽屉：从底部滑出，覆盖式 */
  .mobile-drawer-mask {
    position: fixed;
    inset: 0;
    z-index: 60;
    background: rgba(61, 51, 39, 0.4);
    backdrop-filter: blur(4px);
    display: flex;
    align-items: flex-end;
  }
  .mobile-drawer {
    width: 100%;
    background: var(--color-bg-primary);
    border-radius: 24px 24px 0 0;
    padding: 16px 20px calc(20px + env(safe-area-inset-bottom));
    box-shadow: 0 -8px 32px rgba(61, 51, 39, 0.15);
  }
  .mobile-drawer__header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-family: var(--font-serif);
    font-size: 16px;
    color: var(--color-text-primary);
    margin-bottom: 16px;
    letter-spacing: 0.1em;
  }
  .mobile-drawer__close {
    width: 32px;
    height: 32px;
    border-radius: 50%;
    background: rgba(255, 255, 255, 0.6);
    color: var(--color-text-muted);
    font-size: 22px;
    line-height: 1;
    display: grid;
    place-items: center;
  }
  .mobile-drawer__grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 12px;
  }
  .mobile-drawer__item {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 8px;
    padding: 18px 8px;
    border-radius: var(--radius-lg);
    background: rgba(255, 255, 255, 0.5);
    border: 1px solid var(--color-border);
    color: var(--color-text-secondary);
    transition: all 0.3s var(--ease-soft);
    text-decoration: none;
  }
  .mobile-drawer__item.is-active {
    background: rgba(184, 165, 144, 0.15);
    color: var(--color-accent-dark);
  }
  .mobile-drawer__icon {
    font-size: 30px;
  }
  .mobile-drawer__label {
    font-size: 13px;
    letter-spacing: 0.05em;
  }
  .tabbar-item:focus-visible,
  .mobile-topbar__bell:focus-visible,
  .mobile-drawer__close:focus-visible,
  .mobile-drawer__item:focus-visible {
    outline: 2px solid var(--color-accent-dark);
    outline-offset: 2px;
  }
}

/* 抽屉过渡动画 */
.drawer-enter-active,
.drawer-leave-active {
  transition: opacity 0.3s var(--ease-soft);
}
.drawer-enter-active .mobile-drawer,
.drawer-leave-active .mobile-drawer {
  transition: transform 0.3s var(--ease-soft);
}
.drawer-enter-from,
.drawer-leave-to {
  opacity: 0;
}
.drawer-enter-from .mobile-drawer,
.drawer-leave-to .mobile-drawer {
  transform: translateY(100%);
}
</style>
