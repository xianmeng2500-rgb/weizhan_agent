<template>
  <SiteClosed v-if="siteBlocked" :kind="siteBlocked.kind" :message="siteBlocked.message" />
  <router-view v-else />
</template>

<script setup lang="ts">
import { watch, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import SiteClosed from '@/components/SiteClosed.vue'
import { siteBlocked, clearBlocked } from '@/composables/useSiteBlocked'

const route = useRoute()

// 切换路由时清空提示，避免上一次的关闭状态残留到新页面
watch(
  () => route.fullPath,
  () => clearBlocked()
)

// 关闭页期间 router-view 被卸载、不会再发请求；后台重新上线后，
// 用户切回本页时自动刷新一次，避免一直停留在「微站已关闭」。
function onVisibilityChange() {
  if (document.visibilityState === 'visible' && siteBlocked.value) {
    window.location.reload()
  }
}

onMounted(() => document.addEventListener('visibilitychange', onVisibilityChange))
onUnmounted(() => document.removeEventListener('visibilitychange', onVisibilityChange))
</script>
