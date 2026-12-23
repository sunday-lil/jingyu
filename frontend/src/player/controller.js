// B02: one global audio element and one Web Audio graph for the whole app.
let audioEl = null
let graph = null

export function mergePlaybackIntervals(intervals, start, end) {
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

export function coveredPlaybackSeconds(intervals) {
  return intervals.reduce((total, [s, e]) => total + Math.max(0, e - s), 0)
}

export function getAudioElement() {
  if (typeof window === 'undefined') return null
  if (!audioEl) {
    audioEl = new Audio()
    audioEl.id = 'jingyu-global-audio'
    audioEl.preload = 'metadata'
    audioEl.style.display = 'none'
    if (document.body && !document.getElementById('jingyu-global-audio')) {
      document.body.appendChild(audioEl)
    }
  }
  return audioEl
}

export function connectAudioGraph(audio) {
  if (!audio || typeof window === 'undefined') return null
  if (graph && graph.audio === audio) return graph
  const AC = window.AudioContext || window.webkitAudioContext
  if (!AC) return null
  try {
    const ctx = new AC()
    const source = ctx.createMediaElementSource(audio)
    const analyser = ctx.createAnalyser()
    analyser.fftSize = 256
    analyser.smoothingTimeConstant = 0.82
    source.connect(analyser)
    analyser.connect(ctx.destination)
    graph = { audio, ctx, source, analyser }
    return graph
  } catch (e) {
    console.warn('[player] shared Web Audio graph unavailable', e)
    return null
  }
}
