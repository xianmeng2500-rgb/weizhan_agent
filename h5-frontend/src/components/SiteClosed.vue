<template>
  <div class="closed-page">
    <div class="closed-card">
      <div class="closed-icon" aria-hidden="true">
        <svg viewBox="0 0 24 24">
          <rect x="4" y="10" width="16" height="10" rx="2" />
          <path d="M8 10V7a4 4 0 0 1 8 0v3" />
          <path d="M12 14.5v2.5" />
        </svg>
      </div>
      <h2 class="closed-title">{{ title }}</h2>
      <p class="closed-message">{{ message }}</p>
      <button class="closed-retry" type="button" @click="reload">重新加载</button>
      <p class="closed-hint">如需继续访问，请联系主办方</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { BlockedKind } from '@/composables/useSiteBlocked'

const props = withDefaults(
  defineProps<{
    kind?: BlockedKind
    message?: string
  }>(),
  { kind: 'closed', message: '' }
)

const DEFAULT_TITLE: Record<string, string> = {
  closed: '暂不可访问',
  notfound: '内容不存在',
  error: '页面加载失败',
}

const DEFAULT_MESSAGE: Record<string, string> = {
  closed: '该内容暂不可访问，请联系主办方',
  notfound: '该内容不存在或已下线',
  error: '页面加载失败，请稍后重试',
}

const title = computed(() => DEFAULT_TITLE[props.kind] || DEFAULT_TITLE.closed)
const message = computed(() => props.message || DEFAULT_MESSAGE[props.kind] || DEFAULT_MESSAGE.closed)

function reload() {
  window.location.reload()
}
</script>

<style scoped>
.closed-page {
  min-height: 100vh;
  box-sizing: border-box;
  padding: 24px 20px calc(24px + env(safe-area-inset-bottom));
  padding-top: calc(24px + env(safe-area-inset-top));
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(160deg, #f5f7fb 0%, #eef1f8 100%);
}

.closed-card {
  width: 100%;
  max-width: 320px;
  padding: 32px 24px 28px;
  background: #fff;
  border-radius: 16px;
  box-shadow: 0 8px 24px rgba(31, 45, 61, 0.08);
  text-align: center;
}

.closed-icon {
  width: 56px;
  height: 56px;
  margin: 0 auto 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  background: #f2f3f5;
  color: #909399;
}

.closed-icon svg {
  width: 30px;
  height: 30px;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.8;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.closed-title {
  margin: 0 0 10px;
  font-size: 17px;
  font-weight: 600;
  color: #303133;
}

.closed-message {
  margin: 0;
  font-size: 14px;
  line-height: 1.7;
  color: #606266;
  word-break: break-word;
  white-space: pre-wrap;
}

.closed-retry {
  margin: 18px 0 0;
  padding: 9px 22px;
  font-size: 13px;
  color: #409eff;
  background: #ecf5ff;
  border: 1px solid #b3d8ff;
  border-radius: 20px;
  cursor: pointer;
}
.closed-retry:active { opacity: 0.8; }
.closed-hint {
  margin: 14px 0 0;
  font-size: 12px;
  color: #c0c4cc;
}
</style>
