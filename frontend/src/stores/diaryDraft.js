import { defineStore } from 'pinia'

// A 阶段：只在当前 SPA 会话内存里保留未提交草稿，用于 401 后原地登录恢复。
// 不写 localStorage/sessionStorage；刷新丢失由 B03 的服务端草稿解决。
export const useDiaryDraftStore = defineStore('diaryDraft', {
  state: () => ({ ownerId: null, content: '', mode: 'private' }),
  actions: {
    save(ownerId, content, mode) {
      this.ownerId = ownerId ?? null
      this.content = content || ''
      this.mode = mode || 'private'
    },
    clear() {
      this.ownerId = null
      this.content = ''
      this.mode = 'private'
    },
  },
})
