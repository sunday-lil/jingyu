import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRoute } from 'vue-router'

export function phaseAtHour(hour) {
  if (hour >= 6 && hour < 10) return 'dawn'
  if (hour >= 10 && hour < 17) return 'day'
  if (hour >= 17 && hour < 20) return 'dusk'
  return 'night'
}

export function useIslandTime() {
  const route = useRoute()
  const current = ref(phaseAtHour(new Date().getHours()))
  const refresh = () => { current.value = phaseAtHour(new Date().getHours()) }
  const phases = ['dawn', 'day', 'dusk', 'night']
  const phase = computed(() => phases.includes(route.query.phase) ? route.query.phase : current.value)
  let timer
  onMounted(() => {
    refresh()
    timer = setInterval(refresh, 5 * 60 * 1000)
    document.addEventListener('visibilitychange', refresh)
  })
  onUnmounted(() => {
    clearInterval(timer)
    document.removeEventListener('visibilitychange', refresh)
  })
  return { phase }
}
