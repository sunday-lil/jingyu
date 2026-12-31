<script setup>
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { safeNext } from '@/utils/safeNext'
import RecoveryCodeModal from '@/components/RecoveryCodeModal.vue'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const nickname = ref('')
const password = ref('')
const showPassword = ref(false)
const errorMsg = ref('')
const loading = ref(false)
const recoveryCode = ref('')

onMounted(() => {
  // 已登录直接跳转
  if (userStore.isLoggedIn) {
    router.replace(safeNext(route.query.next))
  }
})

async function handleSubmit() {
  if (!nickname.value.trim()) {
    errorMsg.value = '请输入昵称'
    return
  }
  if (password.value.length < 6) {
    errorMsg.value = '密码至少 6 位'
    return
  }
  errorMsg.value = ''
  loading.value = true
  try {
    const result = await userStore.login(nickname.value.trim(), password.value)
    if (result?.recoveryCode) {
      recoveryCode.value = result.recoveryCode
      return
    }
    router.push(safeNext(route.query.next))
  } catch (e) {
    errorMsg.value = e.message || '登录失败'
  } finally {
    loading.value = false
  }
}
function finishLogin() {
  router.push(safeNext(route.query.next))
}
</script>

<template>
  <div class="auth-page">
    <aside class="auth-aside" aria-hidden="true">
      <div class="auth-aside__scene"><span class="auth-aside__sun"></span><span class="auth-aside__island"></span></div>
      <p class="auth-aside__kicker">JINGYU · A QUIET ISLAND</p>
      <p class="auth-aside__verse">潮声不止，<br>心安自屿。</p>
    </aside>
    <div class="auth-card card">
      <div class="auth-card__icon" aria-hidden="true">静</div>
      <h1 class="auth-card__title">回到静屿</h1>
      <p class="auth-card__verse">"海风记得你的名字"</p>

      <form @submit.prevent="handleSubmit" class="auth-form">
        <div class="form-group">
          <label class="form-label">昵称</label>
          <input
            v-model="nickname"
            type="text"
            class="form-input"
            placeholder="你的昵称"
            autocomplete="username"
          >
        </div>

        <div class="form-group">
          <label class="form-label">密码</label>
          <div class="password-wrap">
            <input
              v-model="password"
              :type="showPassword ? 'text' : 'password'"
              class="form-input"
              placeholder="至少 6 位"
              autocomplete="current-password"
            >
            <button
              type="button"
              class="password-toggle"
              @click="showPassword = !showPassword"
            >{{ showPassword ? '隐藏' : '显示' }}</button>
          </div>
        </div>

        <div class="forgot-row">
          <router-link to="/forgot-password" class="forgot-link">忘记密码？</router-link>
        </div>

        <div v-if="errorMsg" class="form-error">{{ errorMsg }}</div>

        <button type="submit" class="btn btn--primary auth-submit" :disabled="loading">
          {{ loading ? '海风正在确认…' : '回到岛上' }}
        </button>
      </form>

      <div class="auth-card__footer">
        还没来过？<router-link to="/register">开启静屿</router-link>
      </div>
    </div>
    <RecoveryCodeModal
      v-if="recoveryCode"
      :code="recoveryCode"
      @done="finishLogin"
    />
  </div>
</template>

<style scoped>
.auth-page {
  min-height: 70vh;
  display: grid;
  grid-template-columns: minmax(0, 1fr) 420px;
  gap: 48px;
  align-items: center;
  max-width: 960px;
  margin: 0 auto;
  padding: 40px 24px;
}
.auth-aside { text-align: left; }
.auth-aside__scene { position: relative; height: 240px; overflow: hidden; border-radius: 16px; background: linear-gradient(180deg, var(--color-bg-card), var(--color-bg-deep)); border: 1px solid var(--color-border); }
.auth-aside__sun { position: absolute; width: 68px; height: 68px; border-radius: 50%; top: 48px; right: 70px; border: 1px solid var(--color-gold); opacity: .55; }
.auth-aside__island { position: absolute; width: 220px; height: 80px; left: 50%; bottom: 38px; transform: translateX(-50%); border-radius: 50% 50% 8% 8%; background: var(--color-accent); opacity: .85; box-shadow: 0 0 0 16px rgba(62, 92, 75, .08), 0 0 0 36px rgba(62, 92, 75, .04); }
.auth-aside__kicker { margin: 22px 0 8px; font-size: 10px; letter-spacing: .26em; color: var(--color-gold); }
.auth-aside__verse { margin: 0; font-family: var(--font-serif); font-size: 32px; line-height: 1.5; letter-spacing: .14em; color: var(--color-text-primary); }
@media (max-width: 768px) {
  .auth-page { grid-template-columns: 1fr; gap: 0; padding: 20px 14px; min-height: auto; }
  .auth-aside { display: none; }
}
.auth-card {
  max-width: 420px;
  width: 100%;
  padding: 40px 32px;
  text-align: center;
}
.auth-card__icon {
  width: 36px;
  height: 36px;
  border-radius: 3px;
  background: var(--color-accent);
  color: #F7F3E9;
  font-family: var(--font-serif);
  font-size: 18px;
  margin-bottom: 12px;
  display: inline-grid;
  place-items: center;
}
@keyframes float {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-8px); }
}
.auth-card__title {
  font-family: var(--font-serif);
  font-size: 28px;
  font-weight: 400;
  letter-spacing: 0.15em;
  margin: 0 0 8px;
}
.auth-card__verse {
  color: var(--color-text-muted);
  font-style: italic;
  font-family: var(--font-serif);
  margin: 0 0 28px;
  font-size: 14px;
}

.auth-form {
  text-align: left;
}
.form-group {
  margin-bottom: 16px;
}
.form-label {
  display: block;
  font-size: 13px;
  color: var(--color-text-secondary);
  margin-bottom: 6px;
  letter-spacing: 0.05em;
}
.password-wrap {
  position: relative;
}
.password-toggle {
  position: absolute;
  right: 12px;
  top: 50%;
  transform: translateY(-50%);
  font-size: 18px;
  opacity: 0.6;
  transition: opacity 0.2s;
}
.password-toggle:hover { opacity: 1; }

.forgot-row {
  text-align: right;
  margin: -4px 0 10px;
}
.forgot-link {
  color: #9A8F7E;
  font-size: 12.5px;
  text-decoration: none;
}
.forgot-link:hover { color: #8B7B5E; text-decoration: underline; }

.form-error {
  color: #C57878;
  font-size: 13px;
  margin: 8px 0;
  text-align: center;
}

.auth-submit {
  width: 100%;
  margin-top: 12px;
  padding: 14px;
  font-size: 15px;
}
.auth-submit:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.auth-card__footer {
  margin-top: 24px;
  font-size: 14px;
  color: var(--color-text-muted);
}
.auth-card__footer a {
  color: var(--color-accent-dark);
  font-weight: 500;
}

/* 移动端：减小内边距，避开顶部 topbar */
@media (max-width: 768px) {
  .auth-page {
    min-height: auto;
    padding: 20px 14px 60px;
  }
  .auth-card {
    padding: 28px 20px;
  }
  .auth-card__title {
    font-size: 24px;
  }
}
</style>
