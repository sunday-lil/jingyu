<script setup>
import { ref, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import gsap from 'gsap'
import api from '@/api'
import JyIcon from '@/components/icons/JyIcon.vue'

const router = useRouter()
const route = useRoute()
const notes = ref([])
const total = ref(0)
const page = ref(1)
const PAGE_SIZE = 20
const loading = ref(true)
const loadingMore = ref(false)
const loadMoreError = ref('')
const errorMsg = ref('')
const toastVisible = ref(false)
const toastText = ref('')
let toastTimer = null

const showToast = (text) => {
  toastText.value = text
  toastVisible.value = true
  if (toastTimer) clearTimeout(toastTimer)
  toastTimer = setTimeout(() => { toastVisible.value = false }, 2600)
}

const formatDate = (str) => {
  if (!str) return ''
  const d = new Date(str)
  if (isNaN(d.getTime())) return str
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}
const formatDateTime = (str) => {
  if (!str) return ''
  const d = new Date(str)
  if (isNaN(d.getTime())) return str
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

const orbStyle = (i) => ({
  left: `${20 + ((i * 13) % 58)}%`,
  animationDelay: `${i * 0.35}s`,
  fontSize: `${18 + (i % 3) * 3}px`,
})

const playBuriedAnimation = () => new Promise((resolve) => {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    showToast('时光胶囊已封存，到期后会提醒你开启')
    resolve()
    return
  }
  const tl = gsap.timeline({ onComplete: resolve })
  tl.set('.capsule-falling', { opacity: 1, y: -150, scale: 1, rotate: -8 })
    .to('.capsule-falling', { y: 0, rotate: 0, duration: 1.25, ease: 'bounce.out' })
    .to('.tree__canopy', { scale: 1.06, duration: 0.35, yoyo: true, repeat: 1, ease: 'sine.inOut' }, '-=0.35')
    .to('.capsule-falling', { opacity: 0, scale: 0.5, y: 18, duration: 0.45 }, '+=0.15')
    .call(() => showToast('时光胶囊已封存，到期后会提醒你开启'))
})

const fetchNotes = async (reset = true, targetPage = 1) => {
  if (reset) { loading.value = true; errorMsg.value = '' }
  try {
    const res = await api.get('/diary/capsule', { params: { page: targetPage, per_page: PAGE_SIZE, timed_only: true } })
    const items = res?.items || []
    notes.value = reset ? items : [...notes.value, ...items.filter(x => !notes.value.some(y => y.id === x.id))]
    total.value = res?.total ?? notes.value.length
    page.value = targetPage
    await nextTick()
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      loading.value = false
      return
    }
    gsap.from('.tree-scene', { y: 24, duration: 0.9, ease: 'power3.out', clearProps: 'transform' })
    if (document.querySelector('.capsule-note')) {
      gsap.from('.capsule-note', {
        y: 20, duration: 0.6, stagger: 0.07, ease: 'power3.out', clearProps: 'transform',
      })
    }
    if (route.query.buried === '1') {
      // 内容先显示，埋胶囊动画在后台播放，不让页面停留在 loading
      playBuriedAnimation().then(() => router.replace('/diary/capsule'))
    }
  } catch (e) {
    if (reset) errorMsg.value = e.message || '胶囊加载失败'
    else loadMoreError.value = e.message || '加载失败，请重试'
  } finally {
    loading.value = false; loadingMore.value = false
  }
}

const loadMore = async () => {
  if (loadingMore.value || notes.value.length >= total.value) return
  loadingMore.value = true; loadMoreError.value = ''
  await fetchNotes(false, page.value + 1)
}

const goWrite = () => router.push('/diary/write?mode=capsule')
const goTrash = () => router.push('/diary/trash')

const removeNote = async (id) => {
  if (!confirm('确定要把这篇胶囊移入回收站吗？30 天内可恢复，恢复后仅自己可见。')) return
  try {
    await api.delete(`/diary/${id}`)
    notes.value = notes.value.filter(n => n.id !== id)
    total.value = Math.max(0, total.value - 1)
    showToast('已移入回收站，30 天内可恢复')
  } catch (e) {
    alert(e.message || '删除失败')
  }
}

const openLetter = async (note) => {
  try {
    const res = await api.post(`/diary/${note.id}/open`, { operation_id: `open-${note.id}-${note.revision}` })
    Object.assign(note, { content: res.content, status: 'opened', opened_at: res.opened_at, revision: res.revision })
    showToast('时光胶囊已开启')
  } catch (e) {
    showToast(e.message || '还没到开启时间')
  }
}

const extractLetter = async (note) => {
  if (!confirm('把这封已开启的时光胶囊取出为普通私密日记吗？正文和日期会保留，不会重新公开或发奖。')) return
  try {
    const res = await api.post(`/diary/${note.id}/extract`, { revision: note.revision })
    Object.assign(note, { kind: 'note', status: 'note', unlock_at: null, opened_at: null, content: res.content ?? note.content, revision: res.revision })
    showToast('已取出为仅自己可见')
  } catch (e) {
    showToast(e.message || '取出失败')
  }
}

onMounted(() => fetchNotes())
onBeforeUnmount(() => {
  if (toastTimer) clearTimeout(toastTimer)
  gsap.killTweensOf(['.tree-scene', '.capsule-note', '.capsule-falling', '.tree__canopy'])
})
</script>

<template>
  <div class="capsule-view">
    <header class="capsule-header">
      <button class="back-btn" @click="router.push('/diary')">← 回日记海岸</button>
      <h1 class="capsule-title">时光胶囊</h1>
      <p class="capsule-verse">"设定开启日期，到期后在通知中提醒你回来查看。"</p>
      <button class="btn btn--primary" @click="goWrite"><JyIcon name="write" :size="15" /> 写一颗胶囊</button>
      <button class="btn btn--ghost" @click="goTrash"><JyIcon name="trash" :size="15" /> 回收站</button>
    </header>

    <!-- 树下埋胶囊的插画场景 -->
    <section class="tree-scene" aria-hidden="true">
      <div class="tree-scene__sky"></div>
      <div class="tree-scene__stars">
        <span v-for="i in 8" :key="i" :style="{ left: `${8 + i * 10}%`, top: `${12 + (i % 4) * 13}%` }"></span>
      </div>
      <div class="tree">
        <div class="tree__canopy tree__canopy--left"></div>
        <div class="tree__canopy tree__canopy--right"></div>
        <div class="tree__canopy tree__canopy--top"></div>
        <div class="tree__trunk"></div>
        <div class="tree__branch tree__branch--left"></div>
        <div class="tree__branch tree__branch--right"></div>
        <div class="tree__roots"></div>
        <div class="capsule-falling">🫙</div>
        <div class="capsule-orbs">
          <span
            v-for="(note, i) in notes.slice(0, 9)"
            :key="note.id"
            class="capsule-orb"
            :style="orbStyle(i)"
          >🫙</span>
        </div>
      </div>
      <div class="tree-scene__ground"></div>
      <p class="tree-scene__hint">
        {{ total ? `树下已经埋了 ${total} 颗胶囊` : '树下还没有胶囊' }}
      </p>
    </section>

    <section class="capsule-list">
      <div v-if="loading" class="capsule-state">正在拨开树根旁的土…</div>
      <div v-else-if="errorMsg" class="capsule-state">{{ errorMsg }}</div>
      <div v-else-if="notes.length === 0" class="capsule-state">
        <div class="capsule-state__emoji" aria-hidden="true">种</div>
        <p>这里还没有胶囊。写一段不想被海风吹走的话，把它埋在树下。</p>
        <button class="btn btn--primary" @click="goWrite">写第一颗胶囊</button>
      </div>
      <div v-else class="capsule-notes">
        <article v-for="note in notes" :key="note.id" class="capsule-note card" :class="{ 'capsule-note--opened': note.status === 'opened' }">
          <div class="capsule-note__head">
            <span class="capsule-note__date">🌳 {{ formatDate(note.created_at) }}</span>
            <button class="capsule-note__delete" @click="removeNote(note.id)">移入回收站</button>
          </div>
          <template v-if="note.kind === 'capsule'">
            <h3 class="capsule-note__title">🕰 {{ note.title || '未命名时光胶囊' }}</h3>
            <p v-if="note.status === 'sealed'" class="capsule-note__locked">封存中 · 将在 {{ formatDateTime(note.unlock_at) }} 解封</p>
            <p v-else-if="note.status === 'ready'" class="capsule-note__locked">已到期，开启后即可阅读</p>
            <p v-if="note.content" class="capsule-note__content">{{ note.content }}</p>
            <div class="capsule-note__actions">
              <button v-if="note.status !== 'opened'" class="btn btn--ghost" @click="openLetter(note)">开启时光胶囊</button>
              <button v-else class="btn btn--ghost" @click="extractLetter(note)">取出为仅自己可见</button>
            </div>
          </template>
          <p v-else class="capsule-note__content">{{ note.content }}</p>
        </article>
      </div>
      <div v-if="notes.length" class="capsule-pager">
        <p>已显示 {{ notes.length }} / {{ total }} 篇</p>
        <p v-if="loadMoreError" class="capsule-pager__error">{{ loadMoreError }}</p>
        <button v-if="notes.length < total" class="btn btn--ghost" :disabled="loadingMore" @click="loadMore">
          {{ loadingMore ? '加载中…' : (loadMoreError ? '重试加载更多' : '加载更多') }}
        </button>
      </div>
    </section>

    <transition name="toast">
      <div v-if="toastVisible" class="toast">{{ toastText }}</div>
    </transition>
  </div>
</template>

<style scoped>
.capsule-view {
  position: relative;
  max-width: 820px;
  margin: 0 auto;
  padding: 28px 24px 90px;
}
.capsule-header { text-align: center; padding: 30px 0 34px; margin-bottom: 30px; border-bottom: 1px solid var(--color-border-strong); }
.back-btn {
  position: absolute; left: 24px; top: 28px;
  background: none; border: none; color: #8B7B5E;
  cursor: pointer; font-size: 0.9rem;
}
.capsule-title { font-family: var(--font-serif); font-size: clamp(38px, 5vw, 62px); font-weight: 500; line-height: 1.16; letter-spacing: 0.08em; color: var(--color-text-primary); margin: 18px 0 8px; }
.capsule-note--opened { animation: envelope-open 0.45s var(--ease-apple); }
@keyframes envelope-open {
  from { clip-path: polygon(0 0, 100% 0, 100% 35%, 50% 55%, 0 35%); opacity: .4; }
  to { clip-path: polygon(0 0, 100% 0, 100% 100%, 50% 100%, 0 100%); opacity: 1; }
}
@media (max-width: 768px) { .capsule-title { font-size: 35px; } }
.capsule-verse { color: #9A8F7E; font-size: 0.9rem; margin-bottom: 18px; }

.tree-scene {
  position: relative;
  height: 320px;
  margin: 8px 0 28px;
  border-radius: 28px;
  overflow: hidden;
  background: linear-gradient(180deg, #F7F1E5 0%, #E8F0E5 58%, #D8E4D2 100%);
  border: 1px solid rgba(255,255,255,.7);
  box-shadow: 0 12px 36px rgba(139,123,94,.12);
}
.tree-scene__sky {
  position: absolute; inset: 0;
  background: radial-gradient(circle at 72% 18%, rgba(255,244,210,.9), transparent 32%);
}
.tree-scene__stars span {
  position: absolute; width: 3px; height: 3px; border-radius: 50%;
  background: rgba(255,255,255,.9); box-shadow: 0 0 8px #fff;
}
.tree {
  position: absolute; left: 50%; bottom: 30px;
  width: 260px; height: 250px; transform: translateX(-50%);
  transform-origin: 50% 100%;
}
.tree__trunk {
  position: absolute; left: 50%; bottom: 20px;
  width: 22px; height: 125px; margin-left: -11px;
  border-radius: 12px 12px 4px 4px;
  background: linear-gradient(90deg, #8B654A, #B08968 55%, #7A563E);
  z-index: 2;
}
.tree__branch {
  position: absolute; height: 9px; border-radius: 9px;
  background: #8B654A; z-index: 1;
}
.tree__branch--left { left: 50%; bottom: 120px; width: 78px; transform: rotate(24deg); transform-origin: left center; }
.tree__branch--right { right: 50%; bottom: 138px; width: 70px; transform: rotate(-28deg); transform-origin: right center; }
.tree__canopy {
  position: absolute; border-radius: 50%; z-index: 3;
  background: radial-gradient(circle at 35% 30%, #C5DFC0, #8FBE8A 62%, #6F9F74);
  box-shadow: 0 10px 24px rgba(80,120,80,.18);
  animation: canopySway 5s ease-in-out infinite;
}
.tree__canopy--left { width: 112px; height: 94px; left: 6px; bottom: 150px; }
.tree__canopy--right { width: 118px; height: 98px; right: 2px; bottom: 156px; animation-delay: -1.2s; }
.tree__canopy--top { width: 142px; height: 118px; left: 50%; margin-left: -71px; bottom: 194px; animation-delay: -2.4s; }
@keyframes canopySway {
  0%, 100% { transform: translateY(0) rotate(-1deg); }
  50% { transform: translateY(-4px) rotate(1deg); }
}
.tree__roots {
  position: absolute; left: 50%; bottom: 8px; width: 180px; height: 34px;
  margin-left: -90px; border-radius: 50%;
  background: radial-gradient(ellipse at center, rgba(120,94,70,.55), rgba(120,94,70,0) 70%);
}
.capsule-falling {
  position: absolute; left: 50%; top: 0; z-index: 5;
  opacity: 0; transform: translateX(-50%);
  font-size: 30px; filter: drop-shadow(0 4px 8px rgba(90,70,50,.25));
}
.capsule-orbs { position: absolute; left: 50%; bottom: 0; width: 190px; margin-left: -95px; height: 52px; }
.capsule-orb {
  position: absolute; bottom: 4px; opacity: .85;
  animation: orbFloat 3.6s ease-in-out infinite;
  filter: drop-shadow(0 3px 6px rgba(90,70,50,.22));
}
@keyframes orbFloat {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-3px); }
}
.tree-scene__ground {
  position: absolute; left: 0; right: 0; bottom: 0; height: 58px;
  background: linear-gradient(180deg, rgba(168,190,150,0), rgba(143,170,127,.55));
}
.tree-scene__hint {
  position: absolute; left: 0; right: 0; bottom: 8px;
  text-align: center; font-size: 11px; color: #6F7F68; letter-spacing: .08em;
}
.capsule-list { margin-top: 4px; }
.capsule-state { text-align: center; color: #9A8F7E; padding: 32px 16px; }
.capsule-state__emoji { font-size: 2.4rem; margin-bottom: 12px; }
.capsule-notes { display: grid; gap: 14px; }
.capsule-note { padding: 18px 20px; }
.capsule-note__head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
.capsule-note__date { font-size: .78rem; color: #B0A594; }
.capsule-note__delete {
  background: none; border: none; color: #C0AFA0; font-size: .78rem; cursor: pointer;
}
.capsule-note__delete:hover { color: #C97B7B; }
.capsule-note__content { white-space: pre-wrap; line-height: 1.8; color: #5C5348; margin: 0; }

@media (max-width: 768px) {
  .capsule-view { padding: 20px 14px 80px; }
  .capsule-header { position: relative; padding-top: 30px; }
  .back-btn { left: 0; top: 0; }
  .capsule-title { font-size: 1.55rem; }
  .tree-scene { height: 260px; }
  .tree { transform: translateX(-50%) scale(.86); }
}
</style>
