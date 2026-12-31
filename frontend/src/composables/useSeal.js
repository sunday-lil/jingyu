import { readonly, ref } from 'vue'

const current = ref(null)
let serial = 0
let timer

export function useSeal() {
  function clear() {
    clearTimeout(timer)
    current.value = null
  }
  function stamp(text) {
    clearTimeout(timer)
    const label = String(text || '').trim()
    if (!label) return clear()
    current.value = { id: ++serial, text: label }
    const reduced = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches
    timer = setTimeout(() => { current.value = null }, 1400 + (reduced ? 0 : 420))
  }
  return { current: readonly(current), stamp, clear }
}
