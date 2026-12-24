<script setup lang="ts">
import {computed, onMounted, reactive, ref} from 'vue'
import {useI18n} from 'vue-i18n'
import {useRoute, useRouter} from 'vue-router'
import {ElMessage, type FormInstance, type FormRules} from 'element-plus'
import {getCaptcha, login} from '@/api/auth'
import {useAuthStore} from '@/store/auth'
import {usePermissionStore} from '@/store/permission'
import {generateDynamicRoutes} from '@/router'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()
const permissionStore = usePermissionStore()
const {t} = useI18n()

const formRef = ref<FormInstance>()
const loading = ref(false)
const captchaId = ref('')
const captchaImage = ref('')

const form = reactive({
  username: '',
  password: '',
  captchaCode: '',
})

const rules = computed<FormRules>(() => ({
  username: [{required: true, message: t('validation.username.required'), trigger: 'blur'}],
  password: [{required: true, message: t('validation.password.required'), trigger: 'blur'}],
  captchaCode: [{required: true, message: t('validation.captchaCode.required'), trigger: 'blur'}],
}))

const rackUnits = [
  {index: '01', name: 'DATABASE', meta: 'web_admin · DB/0', level: 'up', bars: 4},
  {index: '02', name: 'REDIS', meta: 'cache · web/0', level: 'up', bars: 5},
  {index: '03', name: 'SESSION', meta: 'online users', level: 'up', bars: 3},
  {index: '04', name: 'API', meta: 'rest gateway', level: 'signal', bars: 5},
]

function unitStyle(index: number) {
  return {'--d': index} as Record<string, string | number>
}

async function refreshCaptcha() {
  const res = await getCaptcha()
  captchaId.value = res.captchaId
  captchaImage.value = res.image
}

async function handleSubmit() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  try {
    const result = await login({...form, captchaId: captchaId.value})
    authStore.setLoginResult(result)
    permissionStore.setAuthorities(result.roleCodes, result.permissions)
    await generateDynamicRoutes()
    const redirect = (route.query.redirect as string) || '/dashboard'
    router.replace(redirect)
    ElMessage.success(t('login.success'))
  } catch {
    await refreshCaptcha()
  } finally {
    loading.value = false
  }
}

onMounted(refreshCaptcha)
</script>

<template>
  <div class="login-page">
    <!-- 左侧：机架控制台舞台 -->
    <section class="brand-stage">
      <div class="stage-grid" aria-hidden="true"></div>
      <div class="stage-glow" aria-hidden="true"></div>

      <header class="brand-bar">
        <div class="brand-id">
          <span class="brand-mark" aria-hidden="true">
            <span class="brand-mark__dot"></span>
            <span class="brand-mark__bar"></span>
          </span>
          <div class="brand-id__text">
            <strong>{{ t('login.title') }}</strong>
            <span>RACK CONSOLE</span>
          </div>
        </div>
        <div class="system-badge">
          <span class="led"></span>
          <span>运行正常</span>
        </div>
      </header>

      <div class="brand-copy">
        <h1>掌控每一个节点，<br/>让运行状态清晰可见。</h1>
        <p>集中管理用户、权限、参数与公告，实时掌握数据库、缓存与会话状态。</p>
      </div>

      <div class="rack" aria-hidden="true">
        <div class="rack__head">
          <span>NODE STATUS</span>
          <span class="rack__live"><i></i>LIVE</span>
        </div>
        <div class="rack__stack">
          <div class="rack__rail"></div>
          <div
            v-for="(unit, i) in rackUnits"
            :key="unit.index"
            class="rack-unit"
            :class="{ 'is-signal': unit.level === 'signal' }"
            :style="unitStyle(i)"
          >
            <span class="rack-unit__index">{{ unit.index }}</span>
            <div class="rack-unit__main">
              <strong>{{ unit.name }}</strong>
              <span>{{ unit.meta }}</span>
            </div>
            <div class="rack-unit__meter">
              <i v-for="n in 6" :key="n" :class="{ 'is-on': n <= unit.bars }"></i>
            </div>
            <span class="rack-unit__led"></span>
          </div>
          <div class="rack-scan"></div>
        </div>
      </div>

      <footer class="brand-foot">
        <span>web-framework</span>
        <span>v1.0</span>
      </footer>
    </section>

    <!-- 右侧：登录面板 -->
    <section class="auth-stage">
      <div class="auth-top">
        <span class="auth-top__hint">后台管理系统</span>
      </div>

      <div class="auth-panel">
        <div class="auth-heading">
          <h2>登录控制台</h2>
          <p>使用账号密码与图形验证码完成身份验证</p>
        </div>

        <el-form ref="formRef" :model="form" :rules="rules" class="auth-form" @keyup.enter="handleSubmit">
          <div class="field">
            <span class="field__label">账号</span>
            <el-form-item prop="username">
              <el-input v-model="form.username" :placeholder="t('login.usernamePlaceholder')" size="large" autocomplete="username">
                <template #prefix>
                  <el-icon><User/></el-icon>
                </template>
              </el-input>
            </el-form-item>
          </div>

          <div class="field">
            <span class="field__label">密码</span>
            <el-form-item prop="password">
              <el-input
                v-model="form.password"
                type="password"
                :placeholder="t('login.passwordPlaceholder')"
                size="large"
                show-password
                autocomplete="current-password"
              >
                <template #prefix>
                  <el-icon><Lock/></el-icon>
                </template>
              </el-input>
            </el-form-item>
          </div>

          <div class="field">
            <span class="field__label">验证码</span>
            <div class="captcha-row">
              <el-form-item prop="captchaCode" class="captcha-field">
                <el-input
                  v-model="form.captchaCode"
                  :placeholder="t('login.captchaPlaceholder')"
                  size="large"
                  maxlength="4"
                  autocomplete="off"
                >
                  <template #prefix>
                    <el-icon><Key/></el-icon>
                  </template>
                </el-input>
              </el-form-item>
              <button
                type="button"
                class="captcha-box"
                title="点击刷新验证码"
                aria-label="刷新验证码"
                @click="refreshCaptcha"
              >
                <img v-if="captchaImage" :src="captchaImage" alt="图形验证码" class="captcha-img"/>
                <span class="captcha-refresh">
                  <el-icon><Refresh/></el-icon>
                </span>
              </button>
            </div>
          </div>

          <button
            type="button"
            class="submit-btn"
            :class="{ 'is-loading': loading }"
            :disabled="loading"
            @click="handleSubmit"
          >
            <span class="submit-btn__label">{{ loading ? '正在验证…' : t('login.submit') }}</span>
            <span class="submit-btn__icon" aria-hidden="true">
              <el-icon><component :is="loading ? 'Loading' : 'Right'"/></el-icon>
            </span>
          </button>
        </el-form>

        <div class="auth-note">
          <el-icon><Lock/></el-icon>
          <span>登录态通过 JWT 无状态会话保存在本机浏览器</span>
        </div>
      </div>

      <footer class="auth-foot">
        <span>WEB ADMIN CONSOLE</span>
        <span>© 2026 web-framework</span>
      </footer>
    </section>
  </div>
</template>

<style scoped>
.login-page {
  --stage-obsidian: #0d141d;
  --stage-graphite: #16202c;
  --paper: #f8fafc;
  --ink: #16212d;
  --muted: #617082;
  --line: #d8e0e9;
  --amber: #e0932e;
  --amber-soft: #f4c27a;
  --up: #2e9e6b;

  display: grid;
  grid-template-columns: minmax(0, 1.12fr) minmax(420px, 0.88fr);
  min-height: 100vh;
  background: var(--paper);
  color: var(--ink);
}

/* ============================ 左侧舞台 ============================ */
.brand-stage {
  position: relative;
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  padding: 40px 52px 30px;
  box-sizing: border-box;
  overflow: hidden;
  color: #fff;
  background:
    radial-gradient(90% 70% at 0% 0%, rgba(224, 147, 46, 0.16), transparent 55%),
    radial-gradient(70% 60% at 100% 100%, rgba(64, 106, 148, 0.18), transparent 60%),
    linear-gradient(160deg, #172230 0%, #101924 48%, #0b1118 100%);
}

.stage-grid {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(255, 255, 255, 0.035) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255, 255, 255, 0.035) 1px, transparent 1px);
  background-size: 56px 56px;
  mask-image: radial-gradient(120% 100% at 40% 30%, #000 20%, transparent 78%);
  -webkit-mask-image: radial-gradient(120% 100% at 40% 30%, #000 20%, transparent 78%);
  pointer-events: none;
}

.stage-glow {
  position: absolute;
  top: -160px;
  left: -140px;
  width: 420px;
  height: 420px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(224, 147, 46, 0.2), transparent 68%);
  filter: blur(10px);
  pointer-events: none;
}

.brand-stage::after {
  content: '';
  position: absolute;
  top: 12%;
  bottom: 12%;
  right: 0;
  width: 1px;
  background: linear-gradient(180deg, transparent, rgba(224, 147, 46, 0.45), transparent);
  pointer-events: none;
}

.brand-bar {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.brand-id {
  display: flex;
  align-items: center;
  gap: 12px;
}

.brand-mark {
  position: relative;
  width: 36px;
  height: 36px;
  flex-shrink: 0;
  border-radius: 11px;
  background: linear-gradient(145deg, #f0b25c 0%, #d9851f 100%);
  box-shadow: 0 8px 22px rgba(224, 147, 46, 0.32), inset 0 1px 0 rgba(255, 255, 255, 0.35);
}

.brand-mark__dot {
  position: absolute;
  top: 9px;
  left: 9px;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #1c2531;
}

.brand-mark__bar {
  position: absolute;
  right: 8px;
  bottom: 9px;
  width: 15px;
  height: 4px;
  border-radius: 2px;
  background: #1c2531;
}

.brand-id__text {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.brand-id__text strong {
  font-size: 15px;
  font-weight: 600;
  letter-spacing: 0.03em;
}

.brand-id__text span {
  font-family: var(--font-mono);
  font-size: 10px;
  letter-spacing: 0.18em;
  color: rgba(255, 255, 255, 0.45);
}

.system-badge {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.09);
  font-size: 12px;
  color: rgba(255, 255, 255, 0.72);
}

.led {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--up);
  box-shadow: 0 0 0 3px rgba(46, 158, 107, 0.18), 0 0 10px rgba(46, 158, 107, 0.75);
  animation: led-breathe 2.8s ease-in-out infinite;
}

.brand-copy {
  position: relative;
  z-index: 1;
  margin-top: clamp(44px, 10vh, 104px);
  max-width: 520px;
  animation: rise-in 0.7s cubic-bezier(0.22, 0.61, 0.36, 1) both;
}

.brand-copy h1 {
  margin: 0;
  font-size: clamp(30px, 3.2vw, 42px);
  line-height: 1.28;
  font-weight: 600;
  letter-spacing: 0.01em;
  color: #fff;
}

.brand-copy p {
  margin: 18px 0 0;
  max-width: 480px;
  font-size: 14px;
  line-height: 1.9;
  color: rgba(255, 255, 255, 0.55);
}

/* ------------------------------ 机架 ------------------------------ */
.rack {
  position: relative;
  z-index: 1;
  margin-top: clamp(34px, 7vh, 68px);
  max-width: 470px;
  animation: rise-in 0.75s 0.08s cubic-bezier(0.22, 0.61, 0.36, 1) both;
}

.rack__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
  font-family: var(--font-mono);
  font-size: 10px;
  letter-spacing: 0.16em;
  color: rgba(255, 255, 255, 0.38);
}

.rack__live {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--amber-soft);
}

.rack__live i {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--amber-soft);
  box-shadow: 0 0 8px rgba(244, 194, 122, 0.8);
}

.rack__stack {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding-left: 18px;
}

.rack__rail {
  position: absolute;
  left: 4px;
  top: 4px;
  bottom: 4px;
  width: 2px;
  border-radius: 2px;
  background:
    repeating-linear-gradient(180deg, rgba(255, 255, 255, 0.22) 0 2px, transparent 2px 12px),
    linear-gradient(180deg, rgba(224, 147, 46, 0.5), rgba(255, 255, 255, 0.08));
  opacity: 0.7;
}

.rack-unit {
  position: relative;
  display: flex;
  align-items: center;
  gap: 14px;
  height: 52px;
  padding: 0 16px;
  border-radius: 9px;
  background: linear-gradient(90deg, rgba(255, 255, 255, 0.065) 0%, rgba(255, 255, 255, 0.022) 100%);
  border: 1px solid rgba(255, 255, 255, 0.075);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.04);
  animation: unit-in 0.6s cubic-bezier(0.22, 0.61, 0.36, 1) both;
  animation-delay: calc(0.14s + var(--d) * 0.07s);
  transition: border-color 0.2s ease, background 0.2s ease;
}

.rack-unit:hover {
  border-color: rgba(224, 147, 46, 0.35);
  background: linear-gradient(90deg, rgba(255, 255, 255, 0.085) 0%, rgba(255, 255, 255, 0.03) 100%);
}

.rack-unit.is-signal {
  border-color: rgba(224, 147, 46, 0.28);
  background: linear-gradient(90deg, rgba(224, 147, 46, 0.14) 0%, rgba(255, 255, 255, 0.022) 100%);
}

.rack-unit__index {
  font-family: var(--font-mono);
  font-size: 10.5px;
  color: rgba(255, 255, 255, 0.34);
  width: 18px;
  flex-shrink: 0;
}

.rack-unit__main {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
  flex: 1;
}

.rack-unit__main strong {
  font-family: var(--font-mono);
  font-size: 11.5px;
  font-weight: 500;
  letter-spacing: 0.1em;
  color: rgba(255, 255, 255, 0.86);
}

.rack-unit.is-signal .rack-unit__main strong {
  color: var(--amber-soft);
}

.rack-unit__main span {
  font-size: 11px;
  color: rgba(255, 255, 255, 0.36);
}

.rack-unit__meter {
  display: flex;
  align-items: flex-end;
  gap: 3px;
  height: 22px;
  flex-shrink: 0;
}

.rack-unit__meter i {
  width: 3px;
  height: 6px;
  border-radius: 1px;
  background: rgba(255, 255, 255, 0.12);
}

.rack-unit__meter i:nth-child(2) { height: 10px; }
.rack-unit__meter i:nth-child(3) { height: 14px; }
.rack-unit__meter i:nth-child(4) { height: 18px; }
.rack-unit__meter i:nth-child(5) { height: 13px; }
.rack-unit__meter i:nth-child(6) { height: 20px; }

.rack-unit__meter i.is-on {
  background: linear-gradient(180deg, var(--amber-soft), var(--amber));
  box-shadow: 0 0 8px rgba(224, 147, 46, 0.35);
}

.rack-unit__led {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  flex-shrink: 0;
  background: var(--up);
  box-shadow: 0 0 0 3px rgba(46, 158, 107, 0.14), 0 0 9px rgba(46, 158, 107, 0.65);
}

.rack-unit.is-signal .rack-unit__led {
  background: var(--amber-soft);
  box-shadow: 0 0 0 3px rgba(244, 194, 122, 0.14), 0 0 9px rgba(244, 194, 122, 0.65);
}

.rack-scan {
  position: absolute;
  left: 18px;
  right: 0;
  top: 0;
  height: 64px;
  border-radius: 10px;
  background: linear-gradient(180deg, transparent, rgba(244, 194, 122, 0.1), transparent);
  pointer-events: none;
  animation: scan 5.5s ease-in-out infinite;
  opacity: 0.8;
}

.brand-foot {
  position: relative;
  z-index: 1;
  display: flex;
  justify-content: space-between;
  margin-top: auto;
  padding-top: 24px;
  font-family: var(--font-mono);
  font-size: 10px;
  letter-spacing: 0.14em;
  color: rgba(255, 255, 255, 0.28);
}

/* ============================ 右侧登录 ============================ */
.auth-stage {
  position: relative;
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  padding: 28px 44px 24px;
  box-sizing: border-box;
  background:
    radial-gradient(80% 60% at 100% 0%, rgba(224, 147, 46, 0.1), transparent 58%),
    linear-gradient(180deg, #fbfcfd 0%, #f4f7fa 100%);
}

.auth-top {
  display: flex;
  justify-content: flex-end;
  align-items: center;
  min-height: 28px;
}

.auth-top__hint {
  font-family: var(--font-mono);
  font-size: 10.5px;
  letter-spacing: 0.14em;
  color: #9aa5b4;
}

.auth-panel {
  width: 100%;
  max-width: 392px;
  margin: auto;
  padding: 20px 0;
  animation: rise-in 0.65s 0.06s cubic-bezier(0.22, 0.61, 0.36, 1) both;
}

.auth-heading h2 {
  margin: 0;
  font-size: 30px;
  font-weight: 600;
  letter-spacing: -0.01em;
  color: var(--ink);
}

.auth-heading p {
  margin: 10px 0 0;
  font-size: 13.5px;
  line-height: 1.7;
  color: var(--muted);
}

.auth-form {
  margin-top: 32px;
}

.field {
  margin-bottom: 18px;
}

.field__label {
  display: block;
  margin-bottom: 8px;
  font-size: 12.5px;
  font-weight: 500;
  letter-spacing: 0.02em;
  color: #425062;
}

.auth-form :deep(.el-form-item) {
  margin-bottom: 0;
}

.auth-form :deep(.el-form-item__content) {
  line-height: 1;
}

.auth-form :deep(.el-input__wrapper) {
  min-height: 48px;
  padding: 0 14px;
  border-radius: 12px;
  background: #fff;
  box-shadow: 0 0 0 1px var(--line) inset;
  transition: box-shadow 0.2s ease, background 0.2s ease;
}

.auth-form :deep(.el-input__wrapper:hover) {
  box-shadow: 0 0 0 1px #b9c4d1 inset;
}

.auth-form :deep(.el-input__wrapper.is-focus) {
  box-shadow:
    0 0 0 1.5px var(--amber) inset,
    0 0 0 4px rgba(224, 147, 46, 0.13);
}

.auth-form :deep(.el-input__inner) {
  height: 46px;
  font-size: 14px;
  color: var(--ink);
}

.auth-form :deep(.el-input__inner::placeholder) {
  color: #a0abb9;
}

.auth-form :deep(.el-input__prefix) {
  margin-right: 4px;
  color: #8d99a8;
  font-size: 16px;
}

.auth-form :deep(.el-form-item__error) {
  padding-top: 5px;
  font-size: 12px;
  color: #c2413a;
}

.captcha-row {
  display: flex;
  align-items: flex-start;
  gap: 10px;
}

.captcha-field {
  flex: 1;
  min-width: 0;
}

.captcha-row :deep(.el-input__inner) {
  text-transform: uppercase;
  letter-spacing: 0.12em;
  font-family: var(--font-mono);
}

.captcha-box {
  position: relative;
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 132px;
  height: 48px;
  padding: 0;
  border-radius: 12px;
  border: 1px solid var(--line);
  background: #fff;
  overflow: hidden;
  cursor: pointer;
  transition: border-color 0.2s ease, box-shadow 0.2s ease, transform 0.2s ease;
}

.captcha-box:hover {
  border-color: var(--amber);
  box-shadow: 0 0 0 3px rgba(224, 147, 46, 0.12);
  transform: translateY(-1px);
}

.captcha-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.captcha-refresh {
  position: absolute;
  right: 5px;
  bottom: 5px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  border-radius: 6px;
  background: rgba(22, 33, 45, 0.72);
  color: #fff;
  font-size: 11px;
  opacity: 0;
  transform: scale(0.9);
  transition: opacity 0.18s ease, transform 0.18s ease;
}

.captcha-box:hover .captcha-refresh {
  opacity: 1;
  transform: scale(1);
}

.submit-btn {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  width: 100%;
  height: 50px;
  margin-top: 6px;
  padding: 0 10px 0 20px;
  border-radius: 12px;
  border: 1px solid rgba(255, 255, 255, 0.06);
  background: linear-gradient(135deg, #1d2938 0%, #111a24 100%);
  box-shadow: 0 16px 30px -16px rgba(15, 23, 32, 0.6);
  color: #fff;
  font-family: inherit;
  font-size: 14px;
  font-weight: 500;
  letter-spacing: 0.06em;
  cursor: pointer;
  transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;
}

.submit-btn:hover:not(:disabled) {
  transform: translateY(-1px);
  border-color: rgba(224, 147, 46, 0.45);
  box-shadow: 0 20px 36px -16px rgba(15, 23, 32, 0.72);
}

.submit-btn:active:not(:disabled) {
  transform: translateY(0);
}

.submit-btn:focus-visible,
.captcha-box:focus-visible {
  outline: 2px solid var(--amber);
  outline-offset: 2px;
}

.submit-btn:disabled {
  cursor: wait;
  opacity: 0.85;
}

.submit-btn__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border-radius: 9px;
  background: linear-gradient(145deg, rgba(244, 194, 122, 0.24), rgba(224, 147, 46, 0.16));
  color: var(--amber-soft);
  font-size: 15px;
  transition: transform 0.18s ease, background 0.18s ease;
}

.submit-btn:hover:not(:disabled) .submit-btn__icon {
  transform: translateX(2px);
}

.submit-btn.is-loading .submit-btn__icon {
  animation: spin 0.9s linear infinite;
}

.auth-note {
  display: flex;
  align-items: center;
  gap: 7px;
  margin-top: 20px;
  font-size: 12px;
  color: #8a96a5;
}

.auth-note .el-icon {
  font-size: 13px;
  color: #a5b0bd;
}

.auth-foot {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding-top: 16px;
  font-family: var(--font-mono);
  font-size: 10px;
  letter-spacing: 0.12em;
  color: #a6b0bd;
}

/* ============================ 动效 ============================ */
@keyframes rise-in {
  from {
    opacity: 0;
    transform: translateY(14px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes unit-in {
  from {
    opacity: 0;
    transform: translateX(-10px);
  }
  to {
    opacity: 1;
    transform: translateX(0);
  }
}

@keyframes scan {
  0% {
    transform: translateY(-70px);
    opacity: 0;
  }
  15% {
    opacity: 0.9;
  }
  85% {
    opacity: 0.9;
  }
  100% {
    transform: translateY(250px);
    opacity: 0;
  }
}

@keyframes led-breathe {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.55;
  }
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

/* ============================ 响应式 ============================ */
@media (max-width: 1024px) {
  .login-page {
    grid-template-columns: 1fr;
  }

  .brand-stage {
    min-height: auto;
    padding: 28px 28px 34px;
  }

  .brand-copy {
    margin-top: 34px;
  }

  .brand-copy h1 {
    font-size: 28px;
  }

  .rack {
    display: none;
  }

  .brand-foot {
    display: none;
  }

  .auth-stage {
    min-height: auto;
    padding: 24px 24px 30px;
  }

  .auth-panel {
    margin: 32px auto 40px;
    padding: 0;
  }
}

@media (max-width: 520px) {
  .brand-stage {
    padding: 22px 20px 26px;
  }

  .brand-copy p {
    margin-top: 12px;
  }

  .auth-stage {
    padding: 18px 20px 24px;
  }

  .auth-heading h2 {
    font-size: 26px;
  }

  .captcha-box {
    width: 112px;
  }

  .auth-foot {
    flex-direction: column;
    gap: 4px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .brand-copy,
  .rack,
  .rack-unit,
  .led,
  .rack-scan,
  .auth-panel,
  .submit-btn.is-loading .submit-btn__icon {
    animation: none !important;
  }
}
</style>
