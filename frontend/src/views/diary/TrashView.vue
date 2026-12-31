<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/api'

const router = useRouter()
const items = ref([])
const total = ref(0)
const retentionDays = ref(30)
const loading = ref(true)
const errorMsg = ref('')
const busy = ref(false)
const toast = ref('')
let toastTimer = null

const showToast = (text) => {
  toast.value = text
  if (toastTimer) clearTimeout(toastTimer)
  toastTimer = setTimeout(() => { toast.value = '' }, 2600)
}
const formatDate = (value) => {
  if (!value) return ''
  const d = new Date(value)
  return isNaN(d.getTime()) ? value : `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}
const load = async () => {
  loading.value = true
  errorMsg.value = ''
  try {
    const res = await api.get('/diary/trash', { params: { page: 1, per_page: 100 } })
    items.value = res?.items || []
    total.value = res?.total ?? items.value.length
    retentionDays.value = res?.retention_days ?? 30
  } catch (e) {
    errorMsg.value = e.message || '回收站加载失败'
  } finally {
    loading.value = false
  }
}
const restore = async (item) => {
  if (busy.value) return
  busy.value = true
  try {
    await api.post(`/diary/${item.id}/restore`)
    items.value = items.value.filter(x => x.id !== item.id)
    total.value = Math.max(0, total.value - 1)
    showToast('已恢复为仅自己可见')
  } catch (e) {
    showToast(e.message || '恢复失败')
    await load()
  } finally {
    busy.value = false
  }
}
const emptyTrash = async () => {
  if (busy.value || !items.value.length) return
  if (!confirm(`确定永久清空回收站里的 ${total.value} 篇日记吗？清空后正文和关联留言都无法恢复。`)) return
  busy.value = true
  try {
    const res = await api.delete('/diary/trash')
    items.value = []
    total.value = 0
    showToast(`已永久删除 ${res?.deleted ?? 0} 篇日记`)
  } catch (e) {
    showToast(e.message || '清空失败')
  } finally {
    busy.value = false
  }
}
onMounted(load)
</script>

<template>
  <div class="trash-view">
    <header class="trash-header">
      <button class="btn btn--ghost" @click="router.push('/diary')">← 回日记海岸</button>
      <h1>回收站</h1>
      <p>移入回收站的日记保留 {{ retentionDays }} 天，恢复后仅自己可见，不会重新公开或重新发奖。</p>
      <button class="btn btn--ghost trash-clear" :disabled="busy || !items.length" @click="emptyTrash">清空回收站（{{ total }}）</button>
    </header>
    <div v-if="loading" class="trash-state">回收站加载中…</div>
    <div v-else-if="errorMsg" class="trash-state">{{ errorMsg }} <button class="btn btn--ghost" @click="load">重试</button></div>
    <div v-else-if="!items.length" class="trash-state">回收站是空的</div>
    <ul v-else class="trash-list">
      <li v-for="item in items" :key="item.id" class="trash-item">
        <div class="trash-item__meta">移入时间：{{ formatDate(item.deleted_at) }} · 到期时间：{{ formatDate(item.expires_at) }}</div>
        <p class="trash-item__content">{{ item.content }}</p>
        <button class="btn btn--ghost" :disabled="busy" @click="restore(item)">恢复为仅自己可见</button>
      </li>
    </ul>
    <transition name="toast"><div v-if="toast" class="toast">{{ toast }}</div></transition>
  </div>
</template>

<style scoped>
.trash-view { max-width: 860px; margin: 0 auto; padding: 28px 20px 80px; }
.trash-header { padding: 30px 0 34px; margin-bottom: 30px; border-bottom: 1px solid var(--color-border-strong); }
.trash-header h1 { margin: 16px 0 8px; color: var(--color-text-primary); font-family: var(--font-serif); font-size: clamp(38px, 5vw, 62px); font-weight: 500; line-height: 1.16; letter-spacing: 0.08em; }
.trash-header p { color: var(--color-text-muted); line-height: 1.7; margin-bottom: 14px; }
.trash-state { padding: 48px 16px; text-align: center; color: var(--color-text-muted); }
.trash-list { list-style: none; padding: 0; display: grid; gap: 14px; }
.trash-item { background: rgba(255,255,255,.65); border: 1px solid var(--color-border); border-radius: 18px; padding: 18px; }
@media (max-width: 768px) { .trash-header h1 { font-size: 35px; } }
.trash-item__meta { font-size: 12px; color: var(--color-text-muted); }
.trash-item__content { white-space: pre-wrap; line-height: 1.8; margin: 12px 0; }
</style>
