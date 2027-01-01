<script setup>
import { ref, computed, onBeforeUnmount, onMounted, watch, nextTick } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { usePlayerStore } from '@/stores/player'
import AmbientBackground from '@/components/AmbientBackground.vue'
import GlobalPlayer from '@/components/GlobalPlayer.vue'
import JyIcon from '@/components/icons/JyIcon.vue'
import api from '@/api'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()
const player = usePlayerStore()
watch(() => userStore.userId, (uid) => player.setOwner(uid), { immediate: true })
const writingFocus = ref(false)
const navScrolled = ref(false)
const onNavScroll = () => {
  navScrolled.value = window.scrollY > 24
}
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
  onNavScroll()
  window.addEventListener('scroll', onNavScroll, { passive: true })
  fetchUnread()
  notifTimer = setInterval(() => { if (!document.hidden) fetchUnread() }, 60_000)
  document.addEventListener('focusin', onFocusIn, true)
  document.addEventListener('focusout', onFocusOut, true)
  document.addEventListener('visibilitychange', onPlayerVisibilityChange)
  document.addEventListener('visibilitychange', onVisibilityChange)
  window.addEventListener('notifications-changed', onNotificationsChanged)
})
onBeforeUnmount(() => {
  window.removeEventListener('scroll', onNavScroll)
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
// v2.8：导航文字去掉彩色 emoji，改用统一的单色字标（glyph）+ 短注（en）。
// emoji 只保留在内容卡片里，避免顶栏/底栏变成"表情包拼贴"。
// 顺序与首页功能板块一致：身心调理第一、琴音疗心第二。
const navItems = [
  { name: 'home', label: '静屿', short: '静屿', tab: '首页', path: '/', icon: 'cloud', en: 'Home' },
  { name: 'music-therapy', label: '身心调理', short: '调理', tab: '调理', path: '/music/therapy', icon: 'flower', en: 'Care', hint: '古琴 · 八段锦 · 好物' },
  { name: 'music-list', label: '琴音疗心', short: '琴音', tab: '听曲', path: '/music', icon: 'listen', en: 'Music' },
  { name: 'diary-list', label: '日记海岸', short: '日记', tab: '日记', path: '/diary', icon: 'write', en: 'Diary' },
  { name: 'calendar', label: '情绪日历', short: '日历', tab: '心情', path: '/calendar', icon: 'mood', en: 'Mood' },
  { name: 'shop', label: '落叶花坊', short: '花坊', tab: '花坊', path: '/shop', icon: 'shop', en: 'Shop', hint: '落叶换花种' },
  { name: 'garden', label: '屿上花田', short: '花田', tab: '花田', path: '/garden', icon: 'flower', en: 'Garden', hint: '种下你的花' },
  { name: 'profile', label: '我的', short: '我的', tab: '我的', path: '/profile', icon: 'badge', en: 'Me', hint: '岛屿与统计' },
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
const tabbarMore = computed(() => navByNames(['music-therapy', 'shop', 'garden', 'profile']))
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
  await nextTick()
  requestAnimationFrame(() => drawerCloseEl.value?.focus())
  setTimeout(() => drawerCloseEl.value?.focus(), 80)
}

function closeMoreMenu(restoreFocus = true) {
  if (!mobileMenuOpen.value) return
  mobileMenuOpen.value = false
  toggleBodyScroll(false)
  if (restoreFocus) {
    nextTick(() => {
      requestAnimationFrame(() => moreButtonEl.value?.focus())
      setTimeout(() => moreButtonEl.value?.focus(), 60)
      setTimeout(() => moreButtonEl.value?.focus(), 360)
    })
  }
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
    <header class="desktop-nav safe-top" :class="{ 'desktop-nav--scrolled': navScrolled }">
      <div class="nav-inner nav-inner--desktop">
        <router-link to="/" class="nav-brand" :class="{ 'is-active': activeNav === 'home' }" :aria-current="activeNav === 'home' ? 'page' : undefined">
          <span class="nav-brand__seal" aria-hidden="true">静</span>
          <span class="nav-brand__name">静屿</span>
          <span class="nav-brand__en" aria-hidden="true">Jingyu</span>
        </router-link>

        <nav class="nav-links">
          <router-link
            v-for="item in navItems.slice(1)"
            :key="item.name"
            :to="item.path"
            class="nav-link"
            :class="{ 'is-active': activeNav === item.name }"
            :aria-current="activeNav === item.name ? 'page' : undefined"
          >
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
              <svg class="nav-bell__glyph" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" /><path d="M10 21h4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" /></svg><span v-if="unreadCount > 0" class="nav-bell__badge">{{ unreadCount > 99 ? '99+' : unreadCount }}</span>
            </button>
            <div class="nav-energy" :title="`露水: ${userStore.energy}`" aria-label="露水余额">
              <span class="nav-energy__dot" aria-hidden="true"></span>
              <span class="nav-energy__word">露水</span>
              <span class="nav-energy__num">{{ userStore.energy }}</span>
            </div>
            <button class="nav-user__btn" @click="handleLogout">离开</button>
          </template>
          <template v-else>
            <router-link to="/login" class="nav-user__login">登录</router-link>
            <router-link to="/register" class="nav-user__signup">开启小岛</router-link>
          </template>
        </div>
      </div>
    </header>

    <!-- ── 平板（769-1024px）紧凑顶部导航 ── -->
    <header class="tablet-nav safe-top">
      <div class="nav-inner nav-inner--tablet">
        <router-link to="/" class="nav-brand" :class="{ 'is-active': activeNav === 'home' }" :aria-current="activeNav === 'home' ? 'page' : undefined">
          <span class="nav-brand__seal" aria-hidden="true">静</span>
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
            :aria-current="activeNav === item.name ? 'page' : undefined"
          >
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
              <svg class="nav-bell__glyph" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" /><path d="M10 21h4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" /></svg><span v-if="unreadCount > 0" class="nav-bell__badge">{{ unreadCount > 99 ? '99+' : unreadCount }}</span>
            </button>
            <div class="nav-energy" :title="`露水: ${userStore.energy}`" aria-label="露水余额">
              <span class="nav-energy__dot" aria-hidden="true"></span>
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
        <span class="mobile-topbar__seal" aria-hidden="true">静</span>
        <span class="mobile-topbar__name">静屿</span>
      </router-link>
      <div class="mobile-topbar__right">
        <template v-if="userStore.isLoggedIn">
          <button
            class="mobile-topbar__bell"
            @click="router.push('/notifications')"
            aria-label="通知"
          >
            <svg class="nav-bell__glyph" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" /><path d="M10 21h4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" /></svg><span v-if="unreadCount > 0" class="mobile-topbar__bell-badge">{{ unreadCount > 99 ? '99+' : unreadCount }}</span>
          </button>
          <div class="mobile-topbar__energy">
            <span class="nav-energy__dot" aria-hidden="true"></span>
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
        ><JyIcon :name="player.playing ? 'pause' : 'play'" :size="14" /> <span class="mobile-topbar__sound-title">{{ player.current.title }}</span></button>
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
            <span class="tabbar-item__icon"><JyIcon :name="item.icon" :size="19" /></span>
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
        <span class="tabbar-item__icon" :class="{ 'tabbar-more__icon--rotated': mobileMenuOpen }"><JyIcon name="more" :size="19" /></span>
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
              <span class="mobile-drawer__icon"><JyIcon :name="item.icon" :size="19" /></span>
              <span class="mobile-drawer__label">{{ item.label }}</span>
              <span class="mobile-drawer__hint">{{ item.hint }}</span>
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
 * 桌面端（≥1025px）：纸面顶栏 + 细线分区 + 单色字标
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
    background: rgba(246, 242, 234, 0.82);
    backdrop-filter: blur(18px) saturate(120%);
    -webkit-backdrop-filter: blur(18px) saturate(120%);
  border-bottom: 1px solid var(--color-border);
  border-bottom-color: transparent;
  transition: border-color 0.25s var(--ease-soft), box-shadow 0.25s var(--ease-soft);
}
.desktop-nav--scrolled {
  border-bottom-color: var(--color-border-strong);
  box-shadow: 0 8px 20px -18px rgba(36, 40, 31, 0.25);
}
}

.nav-inner {
  max-width: 1320px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
}
.nav-inner--desktop { height: 64px; padding: 12px 40px; transition: height 0.25s var(--ease-soft), padding 0.25s var(--ease-soft); }
.desktop-nav--scrolled .nav-inner--desktop { height: 56px; padding-top: 6px; padding-bottom: 6px; }
.nav-inner--tablet { padding: 10px 22px; gap: 16px; }

/* 品牌：墨绿印章 + 宋体字 + 极小的拉丁名 */
.nav-brand {
  display: flex;
  align-items: center;
  gap: 10px;
  color: var(--color-text-primary);
  flex-shrink: 0;
}
.nav-brand__seal {
  width: 30px;
  height: 30px;
  display: grid;
  place-items: center;
  background: var(--color-accent);
  color: #F7F3E9;
  font-family: var(--font-serif);
  font-size: 15px;
  line-height: 1;
  border-radius: 3px;
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.18);
  transition: transform 0.4s var(--ease-apple);
}
.nav-brand:hover .nav-brand__seal { transform: rotate(-6deg); }
.nav-brand__name {
  font-family: var(--font-serif);
  font-size: 20px;
  font-weight: 600;
  letter-spacing: 0.24em;
  line-height: 1;
}
.nav-brand__en {
  font-family: var(--font-latin);
  font-size: 10px;
  letter-spacing: 0.32em;
  text-transform: uppercase;
  color: var(--color-text-muted);
  padding-left: 10px;
  margin-left: 2px;
  border-left: 1px solid var(--color-line);
  line-height: 1.2;
}

.nav-links {
  display: flex;
  gap: 2px;
  flex: 1;
  justify-content: center;
}
.nav-links--compact { gap: 0; justify-content: center; }

.nav-link {
  position: relative;
  display: flex;
  align-items: center;
  padding: 10px 13px;
  color: var(--color-text-secondary);
  font-size: 14px;
  letter-spacing: 0.06em;
  transition: color 0.25s var(--ease-soft);
  white-space: nowrap;
}
.nav-link::after {
  content: "";
  position: absolute;
  left: 13px;
  right: auto;
  width: 20px;
  bottom: 4px;
  height: 1px;
  background: var(--color-accent);
  transform: scaleX(0);
  transform-origin: left;
  transition: transform 0.4s var(--ease-apple);
}
.nav-link:hover { color: var(--color-text-primary); }
.nav-link:hover::after { transform: scaleX(0.55); }
.nav-link.is-active { color: var(--color-accent-dark); font-weight: 600; }
.nav-link.is-active::after { transform: scaleX(1); }

/* 平板紧凑：字标 + 极短标签 */
.nav-link--compact {
  flex-direction: column;
  gap: 1px;
  padding: 6px 8px;
}
.nav-link__label--compact { font-size: 11px; letter-spacing: 0.06em; }

.nav-user {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-shrink: 0;
}

/* 露水：细边胶囊 + 墨点，不用表情符号 */
.nav-energy {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 34px;
  padding: 0 12px;
  border: 1px solid var(--color-border-strong);
  border-radius: 999px;
  font-size: 13px;
  color: var(--color-text-secondary);
  background: rgba(255, 252, 246, 0.6);
}
.nav-energy__dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--color-accent);
  box-shadow: 0 0 0 3px var(--color-accent-soft);
}
.nav-energy__word {
  font-size: 11px;
  letter-spacing: 0.16em;
  color: var(--color-text-muted);
}
.nav-energy__num {
  font-family: var(--font-latin);
  font-variant-numeric: tabular-nums;
  font-size: 14px;
  color: var(--color-text-primary);
}

/* 通知：空心圆点计数，不再用彩色铃铛 */
.nav-bell {
  position: relative;
  width: 36px;
  height: 36px;
  display: grid;
  place-items: center;
  border-radius: 50%;
  color: var(--color-text-secondary);
  transition: color 0.25s var(--ease-soft), background 0.25s var(--ease-soft);
  flex-shrink: 0;
}
.nav-bell:hover { color: var(--color-accent-dark); background: var(--color-accent-soft); }
.nav-bell__glyph { width: 19px; height: 19px; display: block; }
.nav-bell__badge {
  position: absolute;
  top: 0;
  right: -1px;
  min-width: 17px;
  height: 17px;
  padding: 0 4px;
  border-radius: 9px;
  background: var(--color-ink);
  color: #F7F3E9;
  font-family: var(--font-latin);
  font-size: 10px;
  line-height: 17px;
  text-align: center;
  border: 1px solid var(--color-bg-primary);
}

.nav-user__btn {
  min-height: 34px;
  padding: 0 4px;
  color: var(--color-text-muted);
  font-size: 13px;
  letter-spacing: 0.08em;
  transition: color 0.25s;
}
.nav-user__btn:hover { color: var(--color-accent-dark); }
.nav-user__btn--compact { padding: 0 2px; }

.nav-user__login {
  display: inline-flex;
  align-items: center;
  min-height: 34px;
  padding: 0 8px;
  font-size: 13px;
  color: var(--color-text-secondary);
  letter-spacing: 0.08em;
}
.nav-user__login:hover { color: var(--color-accent-dark); }
.nav-user__signup {
  display: inline-flex;
  align-items: center;
  min-height: 34px;
  padding: 0 16px;
  border-radius: 999px;
  background: var(--color-accent);
  color: #F7F3E9;
  font-size: 13px;
  letter-spacing: 0.06em;
  transition: background 0.25s var(--ease-soft);
}
.nav-user__signup:hover { background: var(--color-accent-dark); }

.nav-bell:focus-visible,
.nav-user__btn:focus-visible,
.nav-user__login:focus-visible,
.nav-user__signup:focus-visible,
.nav-link:focus-visible,
.nav-brand:focus-visible {
  outline: 2px solid var(--color-accent);
  outline-offset: 3px;
}

/* ── 平板（769-1024px） ── */
@media (min-width: 769px) and (max-width: 1024px) {
  .tablet-nav {
    display: block;
    position: sticky;
    top: 0;
    z-index: 50;
    background: rgba(246, 242, 234, 0.9);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    border-bottom: 1px solid var(--color-border);
  }
  .tablet-nav .nav-brand__name { font-size: 18px; letter-spacing: 0.2em; }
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
    min-height: calc(100dvh - 52px - 86px - env(safe-area-inset-bottom));
    padding-top: 52px;       /* 顶部 topbar 占位 */
    padding-bottom: calc(92px + env(safe-area-inset-bottom));  /* 浮起 tabbar + 间距 */
  }
  /* fullscreen 模式（如全屏阅读页）：不显示 topbar / tabbar，main 占满视口 */
  .main-content--fullscreen {
    min-height: 100dvh;
    padding-top: 0;
    padding-bottom: 0;
  }
  .main-content--player:not(.main-content--fullscreen) {
    padding-bottom: calc(166px + env(safe-area-inset-bottom));
  }
  .mobile-topbar__sound {
    max-width: 148px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
    border: 1px solid var(--color-border); border-radius: 999px;
    min-height: 36px; padding: 0 8px; background: rgba(255,255,255,.7);
    color: var(--color-text-primary); font-size: 11px;
  }
  .mobile-topbar__sound-title { max-width: 120px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
}

@media (min-width: 769px) {
  .main-content--player:not(.main-content--fullscreen) { padding-bottom: 82px; }
}

/* ════════════════════════════════════════
 * 移动端（≤768px）：纸面顶栏 + 浮起的胶囊底栏 + 「更多」手账抽屉
 * ════════════════════════════════════════ */
@media (max-width: 768px) {
  .mobile-topbar {
    display: flex;
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    z-index: 50;
    height: 52px;
    padding: 0 18px;
    padding-top: env(safe-area-inset-top);
    align-items: center;
    justify-content: space-between;
    background: rgba(246, 242, 234, 0.88);
    backdrop-filter: blur(16px) saturate(120%);
    -webkit-backdrop-filter: blur(16px) saturate(120%);
    border-bottom: 1px solid var(--color-border);
  }
  .mobile-topbar__brand {
    display: flex;
    align-items: center;
    gap: 8px;
    color: var(--color-text-primary);
  }
  .mobile-topbar__seal {
    width: 26px;
    height: 26px;
    display: grid;
    place-items: center;
    border-radius: 3px;
    background: var(--color-accent);
    color: #F7F3E9;
    font-family: var(--font-serif);
    font-size: 13px;
    line-height: 1;
  }
  .mobile-topbar__name {
    font-family: var(--font-serif);
    font-size: 17px;
    font-weight: 600;
    letter-spacing: 0.24em;
    line-height: 1;
  }
  .mobile-topbar__right {
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .mobile-topbar__energy {
    display: flex;
    align-items: center;
    gap: 6px;
    min-height: 30px;
    padding: 0 10px;
    border: 1px solid var(--color-border-strong);
    border-radius: 999px;
    background: rgba(255, 252, 246, 0.55);
    font-size: 12px;
    color: var(--color-text-secondary);
    font-family: var(--font-latin);
  }
  .mobile-topbar__bell {
    position: relative;
    width: 44px;
    height: 44px;
    display: grid;
    place-items: center;
    color: var(--color-text-secondary);
    border-radius: 50%;
  }
  .mobile-topbar__bell-badge {
    position: absolute;
    top: 0;
    right: -2px;
    min-width: 15px;
    height: 15px;
    border-radius: 8px;
    background: var(--color-ink);
    color: #F7F3E9;
    font-size: 9px;
    line-height: 15px;
    text-align: center;
    padding: 0 3px;
  }
  .mobile-topbar__logout,
  .mobile-topbar__login {
    min-height: 44px;
    display: inline-flex;
    align-items: center;
    padding: 0 7px;
    color: var(--color-text-secondary);
    font-size: 12px;
    letter-spacing: 0.08em;
  }
  .mobile-topbar__login { color: var(--color-accent-dark); font-weight: 600; }

  /* 底部 tabbar：浮起的纸面胶囊 */
  .mobile-tabbar {
    display: flex;
    position: fixed;
    left: 12px;
    right: 12px;
    bottom: 10px;
    z-index: 50;
    background: rgba(255, 252, 246, 0.93);
    backdrop-filter: blur(20px) saturate(125%);
    -webkit-backdrop-filter: blur(20px) saturate(125%);
    border: 1px solid var(--color-border-strong);
    border-radius: 22px;
    box-shadow: 0 18px 44px -18px rgba(28, 34, 26, 0.38), inset 0 1px 0 rgba(255, 255, 255, 0.6);
    padding: 7px 6px calc(7px + env(safe-area-inset-bottom));
    justify-content: space-around;
    align-items: stretch;
    gap: 2px;
    transition: transform 0.3s var(--ease-soft), opacity 0.3s;
  }
  .mobile-tabbar--shifted { transform: translateY(8px); opacity: 0.6; }

  .tabbar-item {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 2px;
    min-height: 48px;
    padding: 4px 6px;
    border-radius: 15px;
    color: var(--color-text-muted);
    font-size: 10px;
    transition: all 0.3s var(--ease-soft);
    flex: 1;
    min-width: 0;
    background: none;
    border: none;
    cursor: pointer;
    position: relative;
  }
  .tabbar-item.is-active::before {
    content: "";
    position: absolute;
    top: -5px;
    left: 50%;
    width: 4px;
    height: 4px;
    border-radius: 50%;
    background: var(--color-accent);
    transform: translateX(-50%);
  }
  .tabbar-item.is-active { color: var(--color-accent-dark); background: var(--color-accent-soft); }
  .tabbar-item__icon {
    font-family: var(--font-serif);
    font-size: 19px;
    font-weight: 600;
    line-height: 1;
    transition: transform 0.3s var(--ease-soft);
  }
  .tabbar-item.is-active .tabbar-item__icon { transform: translateY(-1px); }
  .tabbar-item__label { font-size: 10px; letter-spacing: 0.08em; }
  .tabbar-more__icon--rotated { transform: rotate(135deg); }
  .tabbar-more.is-active { background: var(--color-accent-soft); color: var(--color-accent-dark); }

  /* 「更多」抽屉：从底部滑出的手账面板 */
  .mobile-drawer-mask {
    position: fixed;
    inset: 0;
    z-index: 60;
    background: rgba(29, 36, 28, 0.42);
    backdrop-filter: blur(5px);
    -webkit-backdrop-filter: blur(5px);
    display: flex;
    align-items: flex-end;
  }
  .mobile-drawer {
    width: 100%;
    max-height: 82dvh;
    overflow-y: auto;
    background: var(--surface-paper), var(--color-bg-primary);
    border-radius: 28px 28px 0 0;
    padding: 10px 20px calc(24px + env(safe-area-inset-bottom));
    box-shadow: 0 -20px 60px rgba(20, 28, 20, 0.28);
  }
  .mobile-drawer::before {
    content: "";
    display: block;
    width: 34px;
    height: 3px;
    border-radius: 3px;
    margin: 0 auto 14px;
    background: var(--color-border-strong);
  }
  .mobile-drawer__header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 18px;
  }
  #mobile-more-title {
    font-family: var(--font-serif);
    font-size: 22px;
    font-weight: 500;
    letter-spacing: 0.16em;
    color: var(--color-text-primary);
  }
  .mobile-drawer__close {
    width: 36px;
    height: 36px;
    border-radius: 50%;
    border: 1px solid var(--color-border);
    color: var(--color-text-secondary);
    font-size: 22px;
    line-height: 1;
    display: grid;
    place-items: center;
  }
  .mobile-drawer__grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 10px;
  }
  .mobile-drawer__item {
    display: grid;
    grid-template-columns: 38px 1fr;
    grid-template-rows: auto auto;
    column-gap: 12px;
    align-items: center;
    text-align: left;
    min-height: 76px;
    padding: 14px;
    border-radius: var(--radius-md);
    background: rgba(255, 252, 246, 0.72);
    border: 1px solid var(--color-border);
    color: var(--color-text-secondary);
    transition: border-color 0.25s, background 0.25s;
  }
  .mobile-drawer__item.is-active {
    background: var(--color-accent-soft);
    border-color: var(--color-accent);
    color: var(--color-accent-dark);
  }
  .mobile-drawer__icon {
    grid-row: 1 / span 2;
    width: 38px;
    height: 38px;
    display: grid;
    place-items: center;
    border-radius: 50%;
    border: 1px solid var(--color-border-strong);
    font-family: var(--font-serif);
    font-size: 16px;
    color: var(--color-accent-dark);
    background: rgba(246, 242, 234, 0.7);
  }
  .mobile-drawer__label {
    align-self: end;
    font-family: var(--font-serif);
    font-size: 15px;
    letter-spacing: 0.06em;
    line-height: 1.3;
  }
  .mobile-drawer__hint {
    align-self: start;
    font-size: 11px;
    color: var(--color-text-muted);
    line-height: 1.4;
  }
  .tabbar-item:focus-visible,
  .mobile-topbar__bell:focus-visible,
  .mobile-drawer__close:focus-visible,
  .mobile-drawer__item:focus-visible,
  .mobile-topbar__brand:focus-visible,
  .mobile-topbar__login:focus-visible {
    outline: 2px solid var(--color-accent);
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
