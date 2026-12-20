import { createApp } from 'vue'
import { createPinia } from 'pinia'
import { MotionPlugin } from '@vueuse/motion'
import App from './App.vue'
import router from './router'
import './assets/styles/main.css'

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.use(MotionPlugin)
app.mount('#app')

// 401 后由 SPA 原地进入登录页，保留当前编辑器组件里的内存草稿；
// 若已经在登录/注册/找回密码页，不重复跳转。
let redirectingToLogin = false
window.addEventListener('jingyu:auth-expired', (event) => {
  const current = router.currentRoute.value
  if (redirectingToLogin || ['login', 'register', 'forgot-password'].includes(current.name)) return
  redirectingToLogin = true
  const next = event.detail?.next || current.fullPath || '/'
  router.push({ name: 'login', query: { next } }).finally(() => {
    redirectingToLogin = false
  })
})
