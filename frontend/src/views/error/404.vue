<script setup lang="ts">
import { useRouter } from 'vue-router'

const router = useRouter()

function goBack() {
  if (window.history.length > 1) {
    router.back()
  } else {
    router.push('/')
  }
}
</script>

<template>
  <div class="not-found">
    <div class="not-found__grid" aria-hidden="true"></div>
    <div class="not-found__glow" aria-hidden="true"></div>

    <div class="not-found__card">
      <div class="not-found__brand">
        <span class="brand-mark" aria-hidden="true">
          <span class="brand-mark__dot"></span>
          <span class="brand-mark__bar"></span>
        </span>
        <span>后台管理系统</span>
      </div>

      <div class="not-found__code">404</div>
      <h1>页面不存在</h1>
      <p>你访问的页面可能已被移除、重命名，或地址输入有误。</p>

      <div class="not-found__actions">
        <button type="button" class="nf-btn nf-btn--primary" @click="router.push('/')">
          <el-icon><HomeFilled /></el-icon>
          返回首页
        </button>
        <button type="button" class="nf-btn" @click="goBack">
          <el-icon><Back /></el-icon>
          返回上一页
        </button>
      </div>

      <div class="not-found__foot">
        <span>WEB ADMIN CONSOLE</span>
        <span>RACK CONSOLE · 404</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.not-found {
  position: relative;
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  box-sizing: border-box;
  overflow: hidden;
  color: #fff;
  background:
    radial-gradient(70% 60% at 15% 10%, rgba(224, 147, 46, 0.16), transparent 55%),
    radial-gradient(60% 60% at 100% 100%, rgba(64, 106, 148, 0.2), transparent 60%),
    linear-gradient(160deg, #172230 0%, #101924 48%, #0b1118 100%);
}

.not-found__grid {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(255, 255, 255, 0.035) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255, 255, 255, 0.035) 1px, transparent 1px);
  background-size: 56px 56px;
  mask-image: radial-gradient(90% 80% at 50% 45%, #000 15%, transparent 78%);
  -webkit-mask-image: radial-gradient(90% 80% at 50% 45%, #000 15%, transparent 78%);
  pointer-events: none;
}

.not-found__glow {
  position: absolute;
  top: 50%;
  left: 50%;
  width: 520px;
  height: 520px;
  transform: translate(-50%, -50%);
  border-radius: 50%;
  background: radial-gradient(circle, rgba(224, 147, 46, 0.14), transparent 68%);
  filter: blur(12px);
  pointer-events: none;
}

.not-found__card {
  position: relative;
  z-index: 1;
  width: 100%;
  max-width: 520px;
  padding: 34px 36px 26px;
  box-sizing: border-box;
  border-radius: 20px;
  background: rgba(20, 28, 39, 0.72);
  border: 1px solid rgba(255, 255, 255, 0.09);
  box-shadow: 0 30px 70px rgba(4, 8, 13, 0.55), inset 0 1px 0 rgba(255, 255, 255, 0.06);
  backdrop-filter: blur(18px) saturate(140%);
  -webkit-backdrop-filter: blur(18px) saturate(140%);
  text-align: center;
}

.not-found__brand {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  font-size: 13px;
  color: rgba(255, 255, 255, 0.68);
  letter-spacing: 0.03em;
}

.brand-mark {
  position: relative;
  width: 28px;
  height: 28px;
  border-radius: 9px;
  background: linear-gradient(145deg, #f0b25c 0%, #d9851f 100%);
  box-shadow: 0 6px 16px rgba(224, 147, 46, 0.3);
}

.brand-mark__dot {
  position: absolute;
  top: 7px;
  left: 7px;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #1c2531;
}

.brand-mark__bar {
  position: absolute;
  right: 6px;
  bottom: 7px;
  width: 12px;
  height: 3px;
  border-radius: 2px;
  background: #1c2531;
}

.not-found__code {
  margin-top: 26px;
  font-family: var(--font-mono);
  font-size: clamp(76px, 14vw, 112px);
  font-weight: 600;
  line-height: 1;
  letter-spacing: 0.04em;
  background: linear-gradient(180deg, #f8d6a6 0%, #e0932e 65%, #9d6318 100%);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  text-shadow: 0 16px 40px rgba(224, 147, 46, 0.16);
}

.not-found__card h1 {
  margin: 8px 0 0;
  font-size: 22px;
  font-weight: 600;
  letter-spacing: 0.02em;
}

.not-found__card p {
  margin: 10px auto 0;
  max-width: 360px;
  font-size: 13px;
  line-height: 1.8;
  color: rgba(255, 255, 255, 0.5);
}

.not-found__actions {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  margin-top: 26px;
  flex-wrap: wrap;
}

.nf-btn {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  height: 40px;
  padding: 0 18px;
  border-radius: 11px;
  border: 1px solid rgba(255, 255, 255, 0.12);
  background: rgba(255, 255, 255, 0.05);
  color: rgba(255, 255, 255, 0.82);
  font-family: inherit;
  font-size: 13px;
  cursor: pointer;
  transition: background 0.18s ease, border-color 0.18s ease, transform 0.18s ease, color 0.18s ease;
}

.nf-btn:hover {
  background: rgba(255, 255, 255, 0.1);
  border-color: rgba(255, 255, 255, 0.22);
  color: #fff;
  transform: translateY(-1px);
}

.nf-btn--primary {
  background: linear-gradient(145deg, #f0b25c, #d9851f);
  border-color: transparent;
  color: #17202c;
  font-weight: 600;
  box-shadow: 0 12px 26px -12px rgba(224, 147, 46, 0.65);
}

.nf-btn--primary:hover {
  background: linear-gradient(145deg, #f4bd70, #e0932e);
  color: #141b25;
  border-color: transparent;
}

.nf-btn:focus-visible {
  outline: 2px solid #f4c27a;
  outline-offset: 2px;
}

.not-found__foot {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-top: 30px;
  padding-top: 14px;
  border-top: 1px solid rgba(255, 255, 255, 0.07);
  font-family: var(--font-mono);
  font-size: 9.5px;
  letter-spacing: 0.14em;
  color: rgba(255, 255, 255, 0.28);
}

@media (max-width: 520px) {
  .not-found__card {
    padding: 26px 20px 20px;
  }
  .not-found__foot {
    flex-direction: column;
    align-items: center;
    gap: 4px;
  }
}
</style>
