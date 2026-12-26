import { defineStore } from 'pinia'
import api from '@/api'
import { useUserStore } from '@/stores/user'
import { getAudioElement } from '@/player/controller'

let attachedAudio = null
let attachedStore = null
let timerHandle = null
let opCounter = 0

function storageKey(ownerId) {
  return `jingyu_player_${ownerId || 'guest'}`
}

function readSaved(ownerId) {
  try {
    const raw = localStorage.getItem(storageKey(ownerId))
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

function trackSnapshot(track) {
  if (!track) return null
  return {
    id: track.id, title: track.title, audio_url: track.audio_url,
    yin_type: track.yin_type, category: track.category,
    duration: track.duration, playable: track.playable,
  }
}

function mergeInterval(intervals, start, end) {
  if (!(end > start)) return intervals
  const list = [...intervals, [start, end]].sort((a, b) => a[0] - b[0])
  const merged = []
  for (const [s, e] of list) {
    const last = merged[merged.length - 1]
    if (last && s <= last[1] + 0.15) last[1] = Math.max(last[1], e)
    else merged.push([s, e])
  }
  return merged
}

function coveredSeconds(intervals) {
  return intervals.reduce((total, [s, e]) => total + Math.max(0, e - s), 0)
}

function ensureAudio(store) {
  const audio = getAudioElement()
  if (!audio) return null
  // The application shell/visualizer may attach before a Pinia store exists.
  // Always refresh the active store reference even when listeners are already wired.
  attachedStore = store
  if (attachedAudio !== audio) {
    attachedAudio = audio
    audio.addEventListener('timeupdate', () => attachedStore?.handleTimeUpdate())
    audio.addEventListener('durationchange', () => attachedStore?.handleDurationChange())
    audio.addEventListener('loadedmetadata', () => attachedStore?.handleMetadata())
    audio.addEventListener('play', () => { if (attachedStore) { attachedStore.playing = true; attachedStore.loading = false } })
    audio.addEventListener('pause', () => { if (attachedStore) { attachedStore.playing = false; attachedStore.savePosition() } })
    audio.addEventListener('waiting', () => { if (attachedStore) attachedStore.loading = true })
    audio.addEventListener('canplay', () => { if (attachedStore) attachedStore.loading = false })
    audio.addEventListener('seeking', () => attachedStore?.handleSeeking())
    audio.addEventListener('seeked', () => attachedStore?.handleSeeked())
    audio.addEventListener('ended', () => attachedStore?.handleEnded())
    audio.addEventListener('error', () => attachedStore?.handleError())
  }
  if (!timerHandle) timerHandle = setInterval(() => attachedStore?.tickTimer(), 500)
  return audio
}

export const usePlayerStore = defineStore('player', {
  state: () => ({
    ownerId: null,
    ownerLoadToken: 0,
    libraryLoading: false,
    current: null,
    queue: [],
    queueIndex: -1,
    playing: false,
    loading: false,
    ready: false,
    currentTime: 0,
    duration: 0,
    progress: 0,
    volume: 0.8,
    mode: 'order',
    errorMessage: '',
    notice: '',
    timerMode: 'off',
    timerEndsAt: 0,
    timerRemaining: 0,
    timerOriginalVolume: null,
    recent: [],
    favorites: [],
    positions: {},
    intervals: [],
    reported: false,
    reportInFlight: false,
    reportAttempts: 0,
    reportRetryAt: 0,
    reportOpId: '',
    lastTime: 0,
    lastSavedAt: 0,
    pendingSeek: null,
    shuffleRemaining: [],
    playToken: 0,
    restoredPosition: 0,
    recentSaveInFlight: false,
    pendingRecentSave: null,
  }),

  getters: {
    hasTrack: (s) => !!s.current,
    status: (s) => {
      if (s.errorMessage) return 'error'
      if (s.loading) return 'loading'
      if (s.playing) return 'playing'
      return s.current ? 'paused' : 'idle'
    },
    statusText: (s) => s.loading ? '加载中…' : (s.errorMessage || s.notice || (s.playing ? '正在播放' : (s.current ? '已暂停' : '未播放'))),
    timerLabel: (s) => s.timerMode === 'end' ? '播完本首停止' : (s.timerMode === 'off' ? '定时关闭' : `${s.timerMode} 分钟`),
    favoriteIds: (s) => new Set(s.favorites.map((x) => x.id)),
  },

  actions: {
    setOwner(ownerId) {
      const uid = ownerId ?? null
      if (uid === this.ownerId) return
      const previousOwner = this.ownerId
      // A guest may start listening before choosing to log in. Attaching an
      // account must not pause or replace that explicitly-started playback.
      if (previousOwner === null && uid !== null) {
        this.ownerId = uid
        const loadToken = ++this.ownerLoadToken
        this.libraryLoading = true
        this.persist()
        api.get('/music/library').then((library) => {
          if (this.ownerId !== uid || this.ownerLoadToken !== loadToken) return
          this.libraryLoading = false
          this.favorites = Array.isArray(library?.favorites) ? library.favorites.map(trackSnapshot) : []
          const recents = Array.isArray(library?.recent) ? library.recent : []
          for (const track of recents) this.positions[track.id] = Number(track.position_seconds) || 0
          // Only use server resume state if the listener has not already
          // started a guest/current track while the request was in flight.
          if (!this.current && recents.length) {
            const recent = recents[0]
            this.current = trackSnapshot(recent)
            this.queue = [this.current]
            this.queueIndex = 0
            this.currentTime = Number(recent.position_seconds) || 0
            this.restoredPosition = this.currentTime
            this.pendingSeek = this.currentTime
            this.duration = recent.duration || 0
            this.progress = this.duration ? Math.min(1, this.currentTime / this.duration) : 0
            this.ready = true
            this.notice = '继续上次播放'
          }
          this.persist()
        }).catch(() => {
          if (this.ownerId === uid && this.ownerLoadToken === loadToken) {
            this.libraryLoading = false
            this.favorites = []
          }
        })
        return
      }
      if (previousOwner) {
        try { localStorage.removeItem(storageKey(previousOwner)) } catch { /* ignore */ }
      }
      const audio = ensureAudio(this)
      this.playToken += 1
      if (audio) {
        audio.pause()
        audio.removeAttribute('src')
        audio.load()
      }
      this.ownerId = uid
      const loadToken = ++this.ownerLoadToken
      this.libraryLoading = !!uid
      this.current = null; this.queue = []; this.queueIndex = -1
      this.playing = false; this.loading = false; this.ready = false
      this.currentTime = 0; this.duration = 0; this.progress = 0
      this.errorMessage = ''; this.notice = ''
      this.timerMode = 'off'; this.timerEndsAt = 0; this.timerRemaining = 0; this.timerOriginalVolume = null
      this.recent = []; this.favorites = []; this.positions = {}
      this.intervals = []; this.reported = false; this.reportInFlight = false; this.reportAttempts = 0; this.reportRetryAt = 0
      this.lastTime = 0; this.lastSavedAt = 0; this.pendingSeek = null; this.shuffleRemaining = []
      if (!uid) { try { localStorage.removeItem(storageKey(null)) } catch { /* ignore */ } return }
      const saved = readSaved(uid)
      if (saved) {
        this.current = saved.current || null
        this.queue = Array.isArray(saved.queue) ? saved.queue : (saved.current ? [saved.current] : [])
        this.queueIndex = this.current ? Math.max(0, this.queue.findIndex((x) => x.id === this.current.id)) : -1
        this.volume = typeof saved.volume === 'number' ? saved.volume : 0.8
        this.mode = saved.mode || 'order'
        this.recent = Array.isArray(saved.recent) ? saved.recent : []
        this.positions = saved.positions || {}
        if (this.current) {
          this.currentTime = this.positions[this.current.id] || 0
          this.restoredPosition = this.currentTime
          this.duration = this.current.duration || 0
          this.progress = this.duration ? Math.min(1, this.currentTime / this.duration) : 0
          this.ready = true
          this.playing = false
          this.notice = '继续上次播放'
        }
      }
      api.get('/music/library').then((library) => {
        if (this.ownerId !== uid || this.ownerLoadToken !== loadToken) return
        this.libraryLoading = false
        this.favorites = Array.isArray(library?.favorites) ? library.favorites.map(trackSnapshot) : []
        const recents = Array.isArray(library?.recent) ? library.recent : []
        for (const track of recents) this.positions[track.id] = Number(track.position_seconds) || 0
        if (recents.length) {
          const recent = this.current
            ? recents.find((item) => item.id === this.current.id)
            : recents[0]
          if (recent && !this.playing) {
            if (!this.current) {
              this.current = trackSnapshot(recent)
              this.queue = [this.current]
              this.queueIndex = 0
            }
            this.currentTime = Number(recent.position_seconds) || 0
            this.restoredPosition = this.currentTime
            this.pendingSeek = this.currentTime
            this.duration = recent.duration || this.duration || 0
            this.progress = this.duration ? Math.min(1, this.currentTime / this.duration) : 0
            this.ready = true
            this.notice = '继续上次播放'
          }
        }
        this.persist()
      }).catch(() => {
        // Offline/library failure does not block playback or reveal another user.
        if (this.ownerId === uid && this.ownerLoadToken === loadToken) {
          this.libraryLoading = false
          this.favorites = []
        }
      })
    },

    persist() {
      if (!this.ownerId || !this.current) return
      try {
        localStorage.setItem(storageKey(this.ownerId), JSON.stringify({
          current: this.current, queue: this.queue, volume: this.volume, mode: this.mode,
          recent: this.recent, favorites: this.favorites, positions: this.positions,
        }))
      } catch { /* storage can be unavailable; playback still works */ }
    },

    async flushPosition() {
      if (!this.current || !this.ownerId) return
      const owner = this.ownerId
      const musicId = this.current.id
      const position = this.currentTime
      this.positions[musicId] = position
      this.persist()
      try {
        await api.put(`/music/recents/${musicId}`, { position_seconds: position })
      } catch {
        // Local snapshot remains available; next play/pause retries the sync.
      }
      if (this.ownerId !== owner) return
    },

    applyTrack(track, startAt = 0, autoplay = true) {
      const audio = ensureAudio(this)
      if (!audio || !track) return Promise.resolve(false)
      if (track.playable === false || !track.audio_url) {
        this.errorMessage = '这首曲目音频准备中，暂不可播放'
        return Promise.resolve(false)
      }
      this.playToken += 1
      const token = this.playToken
      this.errorMessage = ''; this.notice = ''
      this.current = trackSnapshot(track)
      this.currentTime = Math.max(0, startAt || 0)
      this.progress = 0
      this.loading = true
      this.playing = false
      this.ready = true
      this.intervals = []
      this.reported = false
      this.reportInFlight = false
      this.reportAttempts = 0
      this.reportRetryAt = 0
      this.reportOpId = `listen-${this.current.id}-${Date.now()}-${++opCounter}`
      this.lastTime = this.currentTime
      this.lastSavedAt = Date.now()
      this.pendingSeek = this.currentTime
      audio.src = this.current.audio_url
      audio.volume = this.volume
      audio.load()
      this.recent = [this.current, ...this.recent.filter((x) => x.id !== this.current.id)].slice(0, 20)
      this.positions[this.current.id] = this.currentTime
      this.persist()
      if (typeof navigator !== 'undefined' && 'mediaSession' in navigator) {
        try {
          navigator.mediaSession.metadata = new MediaMetadata({ title: this.current.title || '静屿' })
          navigator.mediaSession.setActionHandler('play', () => this.resume())
          navigator.mediaSession.setActionHandler('pause', () => this.pause())
          navigator.mediaSession.setActionHandler('nexttrack', () => this.next())
          navigator.mediaSession.setActionHandler('previoustrack', () => this.prev())
        } catch { /* Media Session optional */ }
      }
      if (!autoplay) return Promise.resolve(true)
      const promise = audio.play()
      if (promise?.then) {
        return promise.then(() => {
          if (token !== this.playToken) return false
          this.playing = true; this.loading = false
          return true
        }).catch(() => {
          if (token !== this.playToken) return false
          this.playing = false; this.loading = false
          this.errorMessage = '这首曲目暂时无法播放，请换一首试试'
          return false
        })
      }
      return Promise.resolve(true)
    },

    playQueue(tracks, index = 0) {
      const list = (tracks || []).filter((x) => x && x.playable !== false)
      const target = (tracks || [])[index]
      if (!target || target.playable === false || !list.length) {
        this.errorMessage = '这首曲目音频准备中，先听一首已经上线的吧'
        return Promise.resolve(false)
      }
      this.queue = list.map(trackSnapshot)
      this.queueIndex = Math.max(0, list.findIndex((x) => x.id === target.id))
      this.shuffleRemaining = []
      return this.applyTrack(target, 0, true)
    },

    toggle() { return this.playing ? this.pause() : this.resume() },
    pause() {
      const audio = ensureAudio(this)
      if (!audio) return
      audio.pause()
      this.playing = false
      this.savePosition()
    },
    resume() {
      const audio = ensureAudio(this)
      if (!audio || !this.current) return Promise.resolve(false)
      if (this.libraryLoading) {
        this.notice = '正在读取上次播放位置…'
        return Promise.resolve(false)
      }
      if (!audio.src || !audio.src.endsWith(this.current.audio_url)) {
        return this.applyTrack(this.current, this.positions[this.current.id] || 0, true)
      }
      this.errorMessage = ''
      const token = this.playToken
      return audio.play().then(() => {
        if (token !== this.playToken) return false
        this.playing = true; this.loading = false
        return true
      }).catch(() => {
        if (token !== this.playToken) return false
        this.playing = false; this.loading = false
        this.errorMessage = '这首曲目暂时无法播放，请换一首试试'
        return false
      })
    },
    close() {
      const audio = ensureAudio(this)
      this.flushPosition()
      this.playToken += 1
      if (audio) { audio.pause(); audio.removeAttribute('src'); audio.load() }
      this.cancelTimer()
      this.current = null; this.queue = []; this.queueIndex = -1
      this.playing = false; this.loading = false; this.ready = false
      this.currentTime = 0; this.duration = 0; this.progress = 0
      this.errorMessage = ''; this.notice = ''
      this.intervals = []; this.reported = false; this.pendingSeek = null
      this.persist()
    },

    next(auto = false) {
      const total = this.queue.length
      if (!total) return false
      if (this.mode === 'repeat-one' && auto) return this.restartCurrent()
      if (this.timerMode === 'end' && auto) { this.finishEndTimer(); return false }
      if (total === 1) {
        if (this.mode === 'repeat-all' && auto) return this.restartCurrent()
        this.stopAtEnd()
        return false
      }
      let idx = this.queueIndex
      if (this.mode === 'shuffle') {
        if (!this.shuffleRemaining.length) {
          this.shuffleRemaining = this.queue.map((_, i) => i).filter((i) => i !== idx)
        }
        idx = this.shuffleRemaining.shift()
      } else {
        const nextIndex = idx + 1
        if (nextIndex >= total) {
          if (this.mode === 'repeat-all') idx = 0
          else { this.stopAtEnd(); return false }
        } else idx = nextIndex
      }
      if (idx === undefined || idx < 0) return false
      this.queueIndex = idx
      this.applyTrack(this.queue[idx], 0, true)
      return true
    },
    prev() {
      const total = this.queue.length
      if (!total) return false
      if (total === 1) { return this.restartCurrent() }
      const idx = (this.queueIndex - 1 + total) % total
      this.queueIndex = idx
      this.applyTrack(this.queue[idx], 0, true)
      return true
    },
    restartCurrent() {
      const audio = ensureAudio(this)
      if (!audio || !this.current) return false
      audio.currentTime = 0
      this.currentTime = 0; this.progress = 0; this.lastTime = 0
      this.intervals = []; this.reported = false
      const p = audio.play()
      if (p?.catch) p.catch(() => { this.playing = false; this.errorMessage = '这首曲目暂时无法播放，请换一首试试' })
      return true
    },
    stopAtEnd() {
      // Manual “next” on the last usable track must also stop the audio;
      // clearing only the UI state leaves sound playing behind “已暂停”.
      const audio = ensureAudio(this)
      if (audio && !audio.paused) audio.pause()
      this.playing = false; this.loading = false
      this.notice = '已经到列表末尾'
    },
    finishEndTimer() {
      const audio = ensureAudio(this)
      if (audio) audio.pause()
      this.playing = false; this.loading = false
      this.timerMode = 'off'; this.timerEndsAt = 0; this.timerRemaining = 0
      this.notice = '已按定时停止'
    },

    seekRatio(ratio) {
      const audio = ensureAudio(this)
      if (!audio || !audio.duration) return
      const value = Math.max(0, Math.min(1, Number(ratio) || 0)) * audio.duration
      audio.currentTime = value
      this.currentTime = value
      this.progress = audio.duration ? value / audio.duration : 0
    },
    setVolume(value) {
      const v = Math.max(0, Math.min(1, Number(value) || 0))
      this.volume = v
      const audio = ensureAudio(this)
      if (audio && this.timerMode !== 'off' && this.timerEndsAt) {
        const remaining = this.timerEndsAt - Date.now()
        audio.volume = remaining <= 8000 ? v * Math.max(0, remaining / 8000) : v
      } else if (audio) audio.volume = v
    },
    saveTimerVolume() {
      if (this.timerMode === 'off') this.timerOriginalVolume = null
      else if (this.timerOriginalVolume === null) this.timerOriginalVolume = this.volume
    },

    setMode(mode) {
      if (['order', 'repeat-all', 'repeat-one', 'shuffle'].includes(mode)) {
        this.mode = mode; this.shuffleRemaining = []; this.persist()
      }
    },
    cycleMode() {
      const modes = ['order', 'repeat-all', 'repeat-one', 'shuffle']
      const next = modes[(modes.indexOf(this.mode) + 1) % modes.length]
      this.setMode(next)
      this.notice = { order: '顺序播放', 'repeat-all': '列表循环', 'repeat-one': '单曲循环', shuffle: '随机播放' }[next]
    },
    toggleFavorite(track = this.current) {
      if (!track) return
      const userStore = useUserStore()
      if (!userStore.isLoggedIn) { this.notice = '登录后可收藏曲目，不会打断当前播放'; return }
      const idx = this.favorites.findIndex((x) => x.id === track.id)
      const removing = idx >= 0
      const owner = this.ownerId
      const promise = removing
        ? api.delete(`/music/favorites/${track.id}`)
        : api.put(`/music/favorites/${track.id}`)
      return promise.then(() => {
        if (this.ownerId !== owner) return
        const current = this.favorites.findIndex((x) => x.id === track.id)
        if (removing && current >= 0) this.favorites.splice(current, 1)
        else if (!removing && current < 0) this.favorites.unshift(trackSnapshot(track))
        this.notice = removing ? '已取消收藏' : '已收藏'
        this.persist()
      }).catch((e) => { this.notice = e.message || '收藏同步失败' })
    },
    isFavorite(track) { return !!track && this.favorites.some((x) => x.id === track.id) },

    setTimer(mode) {
      const audio = ensureAudio(this)
      if (this.timerMode !== 'off' && this.timerOriginalVolume !== null && audio) audio.volume = this.volume
      this.timerOriginalVolume = null
      this.timerMode = mode || 'off'
      this.timerEndsAt = 0
      this.timerRemaining = 0
      if (this.timerMode === 'off') { this.notice = '定时已关闭'; return }
      if (this.timerMode === 'end') { this.notice = '将在本首播完后停止'; return }
      const minutes = Number(this.timerMode)
      if (!minutes) { this.timerMode = 'off'; return }
      this.timerOriginalVolume = this.volume
      this.timerEndsAt = Date.now() + minutes * 60000
      this.timerRemaining = minutes * 60
      this.notice = `将在 ${new Date(this.timerEndsAt).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })} 停止`
    },
    cancelTimer() { this.setTimer('off') },
    tickTimer() {
      if (this.timerMode !== 'on' && this.timerEndsAt) {
        const remaining = this.timerEndsAt - Date.now()
        this.timerRemaining = Math.max(0, Math.ceil(remaining / 1000))
        const audio = attachedAudio
        if (remaining <= 0) {
          if (audio) { audio.pause(); audio.volume = this.volume }
          this.playing = false; this.loading = false
          this.timerMode = 'off'; this.timerEndsAt = 0; this.timerRemaining = 0; this.timerOriginalVolume = null
          this.notice = '已按定时停止'
        } else if (remaining <= 8000 && audio) {
          const base = this.timerOriginalVolume ?? this.volume
          audio.volume = base * (remaining / 8000)
        } else if (audio) {
          audio.volume = this.timerOriginalVolume ?? this.volume
        }
      }
    },

    handleVisibilityChange() {
      if (!this.timerEndsAt) return
      // Reconcile the absolute deadline immediately after sleep/tab suspension.
      this.tickTimer()
    },

    savePosition() {
      if (!this.current) return
      this.positions[this.current.id] = this.currentTime
      this.persist()
      this.queuePositionSync()
    },
    handleDurationChange() {
      const audio = ensureAudio(this)
      if (audio && isFinite(audio.duration)) this.duration = audio.duration
    },
    handleMetadata() {
      const audio = ensureAudio(this)
      if (!audio) return
      const token = this.playToken
      if (isFinite(audio.duration)) this.duration = audio.duration
      if (this.pendingSeek !== null) {
        const requested = this.pendingSeek
        const target = Math.max(0, Math.min(requested, Math.max(0, (audio.duration || 0) - 0.2)))
        if (target > 0) audio.currentTime = target
        this.currentTime = audio.currentTime
        this.lastTime = audio.currentTime
        if (token === this.playToken && requested === this.pendingSeek) this.pendingSeek = null
      }
    },
    handleSeeking() {
      const audio = ensureAudio(this)
      if (this.current) this.positions[this.current.id] = this.currentTime
      if (audio) this.lastTime = audio.currentTime
    },
    handleSeeked() {
      const audio = ensureAudio(this)
      if (!audio) return
      this.currentTime = audio.currentTime
      this.lastTime = audio.currentTime
      this.progress = audio.duration ? Math.min(1, audio.currentTime / audio.duration) : 0
    },
    handleTimeUpdate() {
      const audio = ensureAudio(this)
      if (!audio || !this.current) return
      const t = audio.currentTime || 0
      const dur = isFinite(audio.duration) ? audio.duration : 0
      this.currentTime = t
      if (dur) this.duration = dur
      if (!audio.seeking) {
        const delta = t - this.lastTime
        if (delta > 0 && delta < 2.5) this.intervals = mergeInterval(this.intervals, this.lastTime, t)
      }
      this.lastTime = t
      if (dur) this.progress = Math.min(1, t / dur)
      if (Date.now() - this.lastSavedAt >= 15000) {
        this.lastSavedAt = Date.now()
        this.positions[this.current.id] = t
        this.persist()
        this.queuePositionSync()
      }
      this.maybeReport()
    },
    queuePositionSync() {
      if (!this.current || !this.ownerId) return
      if (this.recentSaveInFlight) {
        this.pendingRecentSave = { ownerId: this.ownerId, musicId: this.current.id, position: this.currentTime }
        return
      }
      this.recentSaveInFlight = true
      const owner = this.ownerId
      const musicId = this.current.id
      const position = this.currentTime
      api.put(`/music/recents/${musicId}`, { position_seconds: position }).catch(() => {}).finally(() => {
        this.recentSaveInFlight = false
        const pending = this.pendingRecentSave
        this.pendingRecentSave = null
        if (pending && pending.ownerId === this.ownerId && pending.musicId === this.current?.id && pending.ownerId === owner) {
          this.currentTime = pending.position
          this.positions[pending.musicId] = pending.position
          this.queuePositionSync()
        }
      })
    },
    maybeReport() {
      if (!this.current || this.reported || this.reportInFlight) return
      if (this.reportRetryAt && Date.now() < this.reportRetryAt) return
      const dur = this.duration || this.current.duration
      if (!dur) return
      if (coveredSeconds(this.intervals) / dur < 0.9) return
      if (this.reportAttempts >= 3) { this.reported = true; return }
      this.reportListen()
    },
    reportListen() {
      const audio = ensureAudio(this)
      const userStore = useUserStore()
      if (!userStore.isLoggedIn) {
        this.reported = true
        this.notice = '登录后听完曲子可获得 1 露水'
        return
      }
      const dur = this.duration || this.current?.duration || 0
      const ratio = dur ? Math.min(1, coveredSeconds(this.intervals) / dur) : 0
      if (!this.current || ratio < 0.9) return
      const token = this.playToken
      const operationId = this.reportOpId
      const trackId = this.current.id
      this.reportInFlight = true
      this.reportAttempts += 1
      this.reportRetryAt = Date.now() + 2000
      api.post('/music/listen-complete', {
        music_id: trackId, progress: ratio, operation_id: operationId,
      }).then((res) => {
        if (token !== this.playToken || trackId !== this.current?.id) return
        this.reportInFlight = false
        this.reported = true
        if (res?.granted) {
          if (typeof res.new_total_energy === 'number') userStore.updateEnergy(res.new_total_energy, res.resource_version)
          if (typeof res.leaves_balance === 'number') userStore.updateResources({ leaves: res.leaves_balance, resource_version: res.resource_version })
          if (Array.isArray(res.new_badges) && res.new_badges.length) {
            this.notice = res.new_badges.map((b) => `${b.image} 解锁徽章「${b.name}」· 赠 ${res.new_leaves} 落叶`).join('  ')
          } else this.notice = '+1 露水 💧'
        } else if (res?.reason) this.notice = res.reason
      }).catch(() => {
        if (token !== this.playToken || trackId !== this.current?.id) return
        this.reportInFlight = false
        if (this.reportAttempts < 3) this.reportRetryAt = Date.now() + 2000
        else { this.reported = true; this.notice = '听完奖励稍后可在网络恢复后重试' }
      })
    },
    handleEnded() {
      const audio = ensureAudio(this)
      if (audio && this.current) {
        const dur = isFinite(audio.duration) ? audio.duration : this.duration
        if (dur) this.intervals = mergeInterval(this.intervals, this.lastTime, dur)
        this.maybeReport()
        this.positions[this.current.id] = 0
        this.currentTime = 0; this.progress = 0; this.lastTime = 0
        this.lastSavedAt = Date.now()
        this.queuePositionSync()
        this.persist()
      }
      if (this.timerMode === 'end') { this.finishEndTimer(); return }
      if (this.mode === 'repeat-one') { this.restartCurrent(); return }
      if (this.timerEndsAt && Date.now() >= this.timerEndsAt) {
        this.finishEndTimer()
        return
      }
      this.next(true)
    },
    handleError() {
      this.playing = false; this.loading = false
      this.errorMessage = '这首曲目暂时无法播放，请换一首试试'
    },
  },
})
