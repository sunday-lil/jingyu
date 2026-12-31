<script setup>
import { ref, computed, onMounted, onBeforeUnmount, nextTick, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import gsap from 'gsap'
import api from '@/api'
import { useUserStore } from '@/stores/user'
import { useDiaryDraftStore } from '@/stores/diaryDraft'
import { useSeal } from '@/composables/useSeal'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()
const draftStore = useDiaryDraftStore()
const { stamp } = useSeal()
const writingFocused = ref(false)
const onWriterFocus = () => { writingFocused.value = true }
const onWriterBlur = (event) => {
  if (!event.currentTarget.contains(event.relatedTarget)) writingFocused.value = false
}

// 日记内容（明文）
const content = ref('')
const submitting = ref(false)
const newOperationId = () => (globalThis.crypto?.randomUUID?.() || `d-${Date.now()}-${Math.random().toString(16).slice(2)}`)
let operationId = newOperationId()
// B03 服务端草稿：每个编辑器实例持有一个 draft_id 与 revision，旧响应不得覆盖新输入。
const serverDraft = ref(null)
const pendingDrafts = ref([])
const draftPromptVisible = ref(false)
const draftStatus = ref('idle')
const lastSavedAt = ref('')
let trailTimer = null
let maxTimer = null
let dirtySince = 0
let savingDraft = false
let needsAnotherSave = false
let draftRevision = 0

// 发布选项：默认仅自己可见（A01）
// - private: 仅自己可见的普通私密日记
// - bottle: 放入漂流瓶（公开可见，允许评论）
// - capsule: 埋进时光胶囊（埋在树下，仅自己可见）
const publishChoice = ref((route.query.mode === 'capsule' || route.query.mode === 'corner') ? 'capsule' : 'private')
const title = ref('')
const unlockPreset = ref('7')
const customUnlock = ref('')

const addOneYear = (date) => {
  const target = new Date(date)
  const month = target.getMonth()
  const day = target.getDate()
  target.setFullYear(target.getFullYear() + 1)
  // 2 月 29 日加一年落到次年 2 月末，不溢出到 3 月。
  if (month === 1 && day === 29) target.setDate(28)
  return target
}
const unlockDate = computed(() => {
  if (publishChoice.value !== 'future') return null
  if (unlockPreset.value === 'custom') {
    const d = customUnlock.value ? new Date(customUnlock.value) : null
    return d && !isNaN(d.getTime()) ? d : null
  }
  const d = new Date()
  d.setHours(9, 0, 0, 0)
  if (unlockPreset.value === 'year') return addOneYear(d)
  d.setDate(d.getDate() + Number(unlockPreset.value))
  return d
})
const unlockPreview = computed(() => {
  const d = unlockDate.value
  if (!d) return '请选择未来的解封日期'
  return `${d.getFullYear()}年${String(d.getMonth() + 1).padStart(2, '0')}月${String(d.getDate()).padStart(2, '0')}日 ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}（本地时间）`
})

// 简易 toast
const toastVisible = ref(false)
const toastText = ref('')
let toastTimer = null
const showToast = (text, duration = 2200) => {
  toastText.value = text
  toastVisible.value = true
  if (toastTimer) clearTimeout(toastTimer)
  toastTimer = setTimeout(() => {
    toastVisible.value = false
  }, duration)
}

const clearDraftTimers = () => {
  if (trailTimer) clearTimeout(trailTimer)
  if (maxTimer) clearTimeout(maxTimer)
  trailTimer = null
  maxTimer = null
}

const draftTime = (value) => {
  if (!value) return ''
  const d = new Date(value)
  if (isNaN(d.getTime())) return ''
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

const draftStatusText = computed(() => {
  if (draftStatus.value === 'saving') return '正在保存草稿…'
  if (draftStatus.value === 'unsaved') return '草稿尚未同步，请先不要关闭'
  if (draftStatus.value === 'saved') return `草稿已保存到你的账号${lastSavedAt.value ? ' ' + draftTime(lastSavedAt.value) : ''}`
  return '草稿会保存到你的账号'
})

// 只在当前 SPA 会话恢复同账号的未提交草稿（A02）；换账号不显示旧稿。
const restoreDraft = () => {
  if (draftStore.ownerId && draftStore.ownerId === userStore.userId && draftStore.content) {
    content.value = draftStore.content
    publishChoice.value = draftStore.mode || 'private'
    return true
  } else if (draftStore.ownerId !== userStore.userId) {
    draftStore.clear()
  }
  return false
}

const applyServerDraft = (d) => {
  serverDraft.value = { id: d.id, revision: d.revision }
  draftRevision = d.revision
  content.value = d.content || ''
  publishChoice.value = d.mode || 'private'
  lastSavedAt.value = d.updated_at || ''
  draftStatus.value = 'saved'
  dirtySince = 0
}

const continueDraft = () => {
  const d = pendingDrafts.value[0]
  if (d) applyServerDraft(d)
  draftPromptVisible.value = false
}

const startNewDraft = () => {
  draftPromptVisible.value = false
  serverDraft.value = null
  draftRevision = 0
  content.value = ''
  publishChoice.value = (route.query.mode === 'capsule' || route.query.mode === 'corner') ? 'capsule' : 'private'
  title.value = ''
  draftStatus.value = 'idle'
  lastSavedAt.value = ''
  dirtySince = 0
  draftStore.clear()
}

const saveDraftNow = async () => {
  clearDraftTimers()
  if (submitting.value || draftPromptVisible.value || !content.value.trim()) return
  if (savingDraft) { needsAnotherSave = true; return }
  savingDraft = true
  draftStatus.value = 'saving'
  const snapContent = content.value
  const snapMode = publishChoice.value
  const snapDraftId = serverDraft.value?.id
  const snapRevision = serverDraft.value?.revision
  try {
    let res
    if (!serverDraft.value) {
      res = await api.post('/diary/drafts', { content: snapContent, mode: snapMode })
    } else {
      res = await api.put(`/diary/drafts/${serverDraft.value.id}`, {
        content: snapContent, mode: snapMode, revision: snapRevision,
      })
    }
    // 只采纳本次实例最新提交的响应；旧草稿的晚到结果直接丢弃。
    if (snapDraftId && serverDraft.value?.id !== snapDraftId) return
    if (!snapDraftId && serverDraft.value && serverDraft.value.id !== res.id) return
    serverDraft.value = { id: res.id, revision: res.revision }
    draftRevision = res.revision
    lastSavedAt.value = res.updated_at || ''
    if (content.value === snapContent && publishChoice.value === snapMode) {
      draftStatus.value = 'saved'
      dirtySince = 0
    } else {
      draftStatus.value = 'unsaved'
      scheduleDraftSave()
    }
  } catch (e) {
    if (e.status === 409 && serverDraft.value) {
      // 两端同时编辑：不覆盖另一端的新版本，把当前内容另存为新草稿副本。
      try {
        const copy = await api.post('/diary/drafts', { content: content.value, mode: publishChoice.value })
        serverDraft.value = { id: copy.id, revision: copy.revision }
        draftRevision = copy.revision
        lastSavedAt.value = copy.updated_at || ''
        draftStatus.value = 'saved'
        dirtySince = 0
        showToast('另一处草稿已更新，当前内容已另存为副本')
      } catch {
        draftStatus.value = 'unsaved'
      }
    } else {
      draftStatus.value = 'unsaved'
    }
  } finally {
    savingDraft = false
    if (needsAnotherSave || content.value !== snapContent || publishChoice.value !== snapMode) {
      needsAnotherSave = false
      scheduleDraftSave()
    }
  }
}

function scheduleDraftSave() {
  if (submitting.value || draftPromptVisible.value) return
  if (!content.value.trim()) {
    clearDraftTimers()
    if (draftStatus.value !== 'saved') draftStatus.value = 'idle'
    return
  }
  if (draftStatus.value !== 'unsaved') draftStatus.value = 'dirty'
  if (!dirtySince) dirtySince = Date.now()
  if (trailTimer) clearTimeout(trailTimer)
  trailTimer = setTimeout(saveDraftNow, 1500)
  if (!maxTimer) {
    const remaining = Math.max(0, 10000 - (Date.now() - dirtySince))
    maxTimer = setTimeout(saveDraftNow, remaining)
  }
}

watch([content, publishChoice], ([text, mode]) => {
  if (text) draftStore.save(userStore.userId, text, mode)
  else draftStore.clear()
  if (!draftPromptVisible.value) scheduleDraftSave()
})

// 提交日记（明文，无密码加密）
const handleSubmit = async () => {
  if (!content.value.trim()) {
    showToast(publishChoice.value === 'bottle' ? '写点什么再让它漂出去吧' : (publishChoice.value === 'capsule' ? '写点什么再埋进树下吧' : '写点什么再保存吧'))
    return
  }
  if ([...content.value.trim()].length > 5000) {
    showToast(`超过 5,000 字，请先精简 ${[...content.value.trim()].length - 5000} 个字`)
    return
  }
  if (submitting.value) return
  clearDraftTimers()
  while (savingDraft) await new Promise(resolve => setTimeout(resolve, 30))
  const isPublic = publishChoice.value === 'bottle'
  const isCapsule = publishChoice.value === 'capsule'
  const isFuture = publishChoice.value === 'future'
  if (isFuture) {
    if (!unlockDate.value) {
      showToast('请选择解封日期和时间')
      return
    }
    if (unlockDate.value.getTime() <= Date.now()) {
      showToast('解封时间必须晚于现在')
      return
    }
  }
  if (isPublic && !window.confirm('公开后其他登录用户可能随机读到全文并留言。请移除姓名、联系方式等个人信息。确认公开这篇日记吗？')) {
    return
  }
  submitting.value = true
  const snapshot = content.value.trim()
  const snapshotMode = publishChoice.value
  const submittedOp = operationId
  const submittedDraftId = serverDraft.value?.id || null
  let savedCleanly = false
  try {
    const res = await api.post('/diary', {
      content: snapshot,
      is_public: isPublic,
      operation_id: submittedOp,
      draft_id: submittedDraftId,
      ...(isFuture ? { kind: 'capsule', title: title.value.trim() || null, unlock_at: unlockDate.value.toISOString() } : {}),
    })
    if (res?.is_public !== undefined && res.is_public !== isPublic) {
      throw new Error('保存结果与所选可见性不一致，请刷新核对')
    }
    // 后端返回 { id, created_at, granted_energy, new_total_energy, new_leaves, leaves_balance, new_badges }
    if (typeof res?.new_total_energy === 'number') {
      userStore.updateEnergy(res.new_total_energy, res.resource_version)
    }
    // v2.4.2：更新落叶余额
    if (typeof res?.leaves_balance === 'number') {
      userStore.updateResources({ leaves: res.leaves_balance, resource_version: res.resource_version })
    }
    // 只有当前编辑内容仍等于本次提交快照时才能清草稿/跳转；
    // 请求期间用户继续输入的新内容必须留在原编辑器里。
    const unchanged = content.value.trim() === snapshot && publishChoice.value === snapshotMode
    operationId = newOperationId()
    if (!unchanged) {
      // 提交成功已删除旧草稿；为请求期间新增的正文开启新的草稿副本。
      serverDraft.value = null
      draftStatus.value = 'unsaved'
      draftStore.save(userStore.userId, content.value, publishChoice.value)
      showToast('上一份已保存，当前修改仍保留，请再保存一次')
      return
    }
    savedCleanly = true
    stamp('存')
    serverDraft.value = null
    draftStatus.value = 'idle'
    dirtySince = 0
    clearDraftTimers()
    draftStore.clear()
    if (Array.isArray(res?.new_badges) && res.new_badges.length > 0) {
      const badgeTexts = res.new_badges.map(b => `${b.image} 解锁徽章「${b.name}」· 赠 ${b.leaves} 落叶`)
      showToast(badgeTexts.join('  '))
    } else if (isPublic) {
      showToast('日记已放入海中 🌊')
    } else if (isFuture) {
      showToast('未来信已封存，到期后才能开启 🕰')
    } else if (isCapsule) {
      showToast('胶囊已埋进树下 🌳')
    } else {
      showToast('已保存，只有你能看到')
    }
    setTimeout(() => {
      stamp('存')
      if (isCapsule) router.push('/diary/capsule?buried=1')
      else if (isFuture) router.push('/diary/capsule')
      else router.push('/diary')
    }, 700)
  } catch (e) {
    if (e.status === 409) {
      operationId = newOperationId()
      showToast('上一份已保存，当前修改还未保存；再点一次将作为新日记保存')
    } else {
      showToast(e.message || '提交失败，请稍后再试')
    }
  } finally {
    submitting.value = false
    if (!savedCleanly && content.value.trim() && !draftPromptVisible.value) {
      dirtySince = Date.now()
      scheduleDraftSave()
    }
  }
}

const fetchServerDrafts = async () => {
  try {
    const res = await api.get('/diary/drafts')
    pendingDrafts.value = res?.items || []
    if (!content.value.trim() && pendingDrafts.value.length) draftPromptVisible.value = true
  } catch {
    // 草稿列表失败不阻塞写作；输入后仍可尝试保存。
  }
}

onMounted(() => {
  const restored = restoreDraft()
  if (!restored) fetchServerDrafts()
  nextTick(() => {
    // 只做位移动画，不设 opacity 初始态（防动画中断后永久不可见）
    gsap.from('.write-header', { y: -20, duration: 0.6, ease: 'power2.out' })
    gsap.from('.write-form > *', {
      y: 20,
      duration: 0.6,
      stagger: 0.1,
      ease: 'power3.out',
    })
  })
})

onBeforeUnmount(() => {
  clearDraftTimers()
  if (content.value.trim() && !submitting.value && dirtySince && !draftPromptVisible.value) {
    saveDraftNow()
  }
  if (toastTimer) clearTimeout(toastTimer)
})
</script>

<template>
  <div class="diary-write-view" :class="{ 'diary-write-view--focused': writingFocused }">
    <!-- 大海动效背景（SVG 波浪 + CSS 动画） -->
    <div class="sea-bg" aria-hidden="true">
      <svg class="sea-bg__wave sea-bg__wave--1" viewBox="0 0 1440 200" preserveAspectRatio="none">
        <path d="M0,100 C240,160 480,40 720,100 C960,160 1200,40 1440,100 L1440,200 L0,200 Z" fill="rgba(168, 197, 232, 0.18)"/>
      </svg>
      <svg class="sea-bg__wave sea-bg__wave--2" viewBox="0 0 1440 200" preserveAspectRatio="none">
        <path d="M0,120 C240,60 480,180 720,120 C960,60 1200,180 1440,120 L1440,200 L0,200 Z" fill="rgba(197, 213, 232, 0.22)"/>
      </svg>
      <svg class="sea-bg__wave sea-bg__wave--3" viewBox="0 0 1440 200" preserveAspectRatio="none">
        <path d="M0,140 C240,100 480,170 720,140 C960,100 1200,170 1440,140 L1440,200 L0,200 Z" fill="rgba(232, 240, 246, 0.32)"/>
      </svg>
    </div>

    <header class="write-header">
      <button class="back-btn" @click="router.push('/diary')">← 回海岸</button>
      <h1 class="write-title">写一篇日记</h1>
      <p class="write-verse">"写下心事，让它随浪花漂去远方"</p>
    </header>

    <div v-if="draftPromptVisible" class="draft-prompt card">
      <h2>发现一篇保存在你账号里的草稿</h2>
      <p>最近保存：{{ draftTime(pendingDrafts[0]?.updated_at) || '未知时间' }}。继续编辑不会重复新建日记，也不会发放写日记奖励。</p>
      <div class="draft-prompt__actions">
        <button class="btn btn--primary" @click="continueDraft">继续上次草稿</button>
        <button class="btn btn--ghost" @click="startNewDraft">新建一篇（保留旧草稿）</button>
      </div>
    </div>

    <div v-else class="write-form card">
      <!-- 日记内容（明文，无 emoji 选择，无密码加密） -->
      <div class="form-group">
        <label class="form-label">日记内容</label>
        <input v-model="title" class="form-input future-title" maxlength="100" placeholder="标题（可选，未来信未开启时只显示标题与日期）">
        <textarea
          v-model="content"
          class="form-input content-area"
          placeholder="此刻心里在想什么…"
          rows="10"
          @focus="onWriterFocus"
          @blur="onWriterBlur"
        ></textarea>
        <div class="content-hint content-hint--row">
          <span>日记将以明文保存，可随时回看 · {{ draftStatusText }}</span>
          <span :class="{ 'is-over': [...content].length > 5000 }">{{ [...content].length }} / 5000</span>
        </div>
      </div>

      <!-- 发布选项 -->
      <div class="form-group">
        <label class="form-label">放归何处</label>
        <div class="publish-options">
          <label
            class="publish-option"
            :class="{ 'is-active': publishChoice === 'private' }"
          >
            <input
              type="radio"
              v-model="publishChoice"
              value="private"
              :disabled="submitting"
              class="publish-option__radio"
            >
            <span class="publish-option__icon">🔒</span>
            <span class="publish-option__body">
              <span class="publish-option__title">仅自己可见</span>
              <span class="publish-option__desc">保存到你的私密日记，不会出现在漂流瓶</span>
            </span>
          </label>
          <label
            class="publish-option"
            :class="{ 'is-active': publishChoice === 'bottle' }"
          >
            <input
              type="radio"
              v-model="publishChoice"
              value="bottle"
              :disabled="submitting"
              class="publish-option__radio"
            >
            <span class="publish-option__icon">🍾</span>
            <span class="publish-option__body">
              <span class="publish-option__title">放入漂流瓶</span>
              <span class="publish-option__desc">公开可见 · 陌生人可拾取并留鼓励</span>
            </span>
          </label>
          <label
            class="publish-option"
            :class="{ 'is-active': publishChoice === 'capsule' }"
          >
            <input
              type="radio"
              v-model="publishChoice"
              value="capsule"
              :disabled="submitting"
              class="publish-option__radio"
            >
            <span class="publish-option__icon">🌳</span>
            <span class="publish-option__body">
              <span class="publish-option__title">埋进时光胶囊</span>
              <span class="publish-option__desc">埋在树下 · 仅自己可见，等时间替你保管</span>
            </span>
          </label>
          <label
            class="publish-option"
            :class="{ 'is-active': publishChoice === 'future' }"
          >
            <input
              type="radio"
              v-model="publishChoice"
              value="future"
              :disabled="submitting"
              class="publish-option__radio"
            >
            <span class="publish-option__icon">🕰</span>
            <span class="publish-option__body">
              <span class="publish-option__title">写给未来的信</span>
              <span class="publish-option__desc">封存到指定日期 · 到期前服务端不返回正文</span>
            </span>
          </label>
        </div>
        <div v-if="publishChoice === 'future'" class="future-schedule">
          <div class="future-schedule__presets">
            <button type="button" class="btn btn--ghost" :class="{ 'is-active': unlockPreset === '7' }" @click="unlockPreset = '7'">7 天后</button>
            <button type="button" class="btn btn--ghost" :class="{ 'is-active': unlockPreset === '30' }" @click="unlockPreset = '30'">30 天后</button>
            <button type="button" class="btn btn--ghost" :class="{ 'is-active': unlockPreset === '100' }" @click="unlockPreset = '100'">100 天后</button>
            <button type="button" class="btn btn--ghost" :class="{ 'is-active': unlockPreset === 'year' }" @click="unlockPreset = 'year'">一年后</button>
            <button type="button" class="btn btn--ghost" :class="{ 'is-active': unlockPreset === 'custom' }" @click="unlockPreset = 'custom'">自定义</button>
          </div>
          <input v-if="unlockPreset === 'custom'" v-model="customUnlock" type="datetime-local" class="form-input" aria-label="自定义解封时间">
          <p class="future-schedule__preview">预计解封：{{ unlockPreview }}。封存后到期前不可阅读；到期后需手动开启。</p>
        </div>
      </div>

      <!-- 提交 -->
      <button class="btn btn--primary submit-btn" :disabled="submitting" @click="handleSubmit">
        {{ submitting ? '正在保存…' : (publishChoice === 'bottle' ? '🌊 放入海中' : (publishChoice === 'capsule' ? '🌳 埋进树下' : (publishChoice === 'future' ? '🕰 封存未来信' : '🔒 保存私密日记'))) }}
      </button>
    </div>

    <!-- toast -->
    <transition name="toast">
      <div v-if="toastVisible" class="toast">{{ toastText }}</div>
    </transition>
  </div>
</template>

<style scoped>
.diary-write-view {
  max-width: 720px;
  margin: 0 auto;
  padding: 32px 24px 80px;
  position: relative;
}
.diary-write-view--focused .write-header,
.diary-write-view--focused .write-form > *:not(.form-group:first-child):not(.submit-btn),
.diary-write-view--focused .form-group:first-child > .form-label,
.diary-write-view--focused .form-group:first-child > .content-hint,
.diary-write-view--focused .sea-bg {
  opacity: 0.4;
  transition: opacity 0.35s var(--ease-soft);
}

/* 大海动效背景 */
.sea-bg {
  position: fixed;
  inset: 0;
  pointer-events: none;
  z-index: 0;
  overflow: hidden;
}
.sea-bg__wave {
  position: absolute;
  left: 0;
  right: 0;
  width: 200%;
  height: 220px;
  bottom: 0;
}
.sea-bg__wave--1 {
  animation: wave-slide 18s linear infinite;
  opacity: 0.7;
}
.sea-bg__wave--2 {
  animation: wave-slide 26s linear infinite reverse;
  opacity: 0.6;
  bottom: -10px;
}
.sea-bg__wave--3 {
  animation: wave-slide 32s linear infinite;
  opacity: 0.8;
  bottom: -20px;
}
@keyframes wave-slide {
  0%   { transform: translateX(0); }
  100% { transform: translateX(-50%); }
}

/* 内容上浮到 z=1 */
.write-header,
.write-form,
.toast {
  position: relative;
  z-index: 1;
}

/* 平板紧凑 */
@media (min-width: 769px) and (max-width: 1024px) {
  .diary-write-view {
    padding: 28px 20px 72px;
  }
}

.write-header {
  margin-bottom: 24px;
}
.back-btn {
  font-size: 13px;
  color: var(--color-text-muted, #8B7B5E);
  margin-bottom: 14px;
  padding: 0;
  transition: color 0.2s;
  background: transparent;
  border: none;
  cursor: pointer;
}
.back-btn:hover {
  color: var(--color-accent-dark, #8B7B5E);
}
.write-title {
  font-family: var(--font-serif, serif);
  font-size: 28px;
  color: var(--color-text-primary, #3D3327);
  margin: 0 0 6px;
  font-weight: 500;
  letter-spacing: 0.1em;
}
.write-verse {
  font-family: var(--font-serif, serif);
  font-style: italic;
  font-size: 14px;
  color: var(--color-text-muted, #8B7B5E);
  margin: 0;
}

.write-form {
  padding: 32px 28px;
}

.form-group {
  margin-bottom: 24px;
}
.form-label {
  display: block;
  font-size: 13px;
  color: var(--color-text-secondary, #5C4F3E);
  margin-bottom: 10px;
  letter-spacing: 0.05em;
}

.content-area {
  resize: vertical;
  min-height: 220px;
  line-height: 1.8;
  font-size: 15px;
}
.content-hint {
  margin-top: 8px;
  font-size: 12px;
  color: var(--color-text-muted, #8B7B5E);
}

/* 发布选项 */
.publish-options {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.publish-option {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 14px 18px;
  background: rgba(255, 255, 255, 0.6);
  border: 1.5px solid var(--color-border, rgba(139, 123, 94, 0.15));
  border-radius: var(--radius-md, 14px);
  cursor: pointer;
  transition: all 0.25s var(--ease-soft, ease);
}
.publish-option:hover {
  background: rgba(255, 255, 255, 0.9);
  transform: translateY(-2px);
}
.publish-option.is-active {
  background: linear-gradient(135deg, rgba(184, 165, 144, 0.18), rgba(255, 255, 255, 0.7));
  border-color: var(--color-accent, #B8A590);
  box-shadow: 0 4px 14px rgba(184, 165, 144, 0.22);
}
.publish-option__radio {
  position: absolute;
  opacity: 0;
  pointer-events: none;
}
.publish-option__icon {
  font-size: 28px;
  line-height: 1;
  flex-shrink: 0;
}
.publish-option__body {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.publish-option__title {
  font-family: var(--font-serif, serif);
  font-size: 15px;
  color: var(--color-text-primary, #3D3327);
  letter-spacing: 0.05em;
}
.publish-option__desc {
  font-size: 12px;
  color: var(--color-text-muted, #8B7B5E);
  letter-spacing: 0.03em;
}

.submit-btn {
  width: 100%;
  padding: 14px;
  font-size: 15px;
}
.submit-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

/* toast */
.toast {
  position: fixed;
  bottom: 60px;
  left: 50%;
  transform: translateX(-50%);
  background: rgba(90, 70, 50, 0.9);
  color: #fff;
  padding: 10px 22px;
  border-radius: 20px;
  font-size: 14px;
  z-index: 200;
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.2);
  backdrop-filter: blur(6px);
  max-width: 80%;
  text-align: center;
  line-height: 1.5;
}
.toast-enter-active,
.toast-leave-active {
  transition: opacity 0.3s, transform 0.3s;
}
.toast-enter-from,
.toast-leave-to {
  opacity: 0;
  transform: translateX(-50%) translateY(10px);
}
.draft-prompt {
  padding: 28px 24px;
  text-align: center;
}
.draft-prompt h2 { margin: 0 0 10px; color: var(--color-text-primary); }
.draft-prompt p { color: var(--color-text-muted); line-height: 1.7; }
.draft-prompt__actions { display: flex; justify-content: center; gap: 12px; flex-wrap: wrap; margin-top: 18px; }
.future-title { margin-bottom: 10px; }
.future-schedule { margin-top: 14px; padding: 14px; border-radius: 14px; background: rgba(184,165,144,.1); }
.future-schedule__presets { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 10px; }
.future-schedule__presets .is-active { border-color: var(--color-accent-dark); color: var(--color-accent-dark); }
.future-schedule__preview { margin: 10px 0 0; color: var(--color-text-muted); font-size: 13px; line-height: 1.7; }

/* ── 移动端（≤768px）：差异化布局 ── */
@media (max-width: 768px) {
  .diary-write-view {
    padding: 20px 14px 60px;
  }
  .write-title {
    font-size: 24px;
  }
  .write-form {
    padding: 20px 16px;
  }
  .content-area {
    min-height: 240px;
    font-size: 15px;
  }
  .publish-option {
    padding: 12px 14px;
    gap: 10px;
  }
  .publish-option__icon {
    font-size: 24px;
  }
  /* toast 上移避开 tabbar */
  .toast {
    bottom: calc(90px + env(safe-area-inset-bottom));
  }
}
</style>
