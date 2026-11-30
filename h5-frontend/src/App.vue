<template>
  <SiteClosed v-if="siteBlocked" :kind="siteBlocked.kind" :message="siteBlocked.message" />
  <router-view v-else />
</template>

<script setup lang="ts">
import { watch } from 'vue'
import { useRoute } from 'vue-router'
import SiteClosed from '@/components/SiteClosed.vue'
import { siteBlocked, clearBlocked } from '@/composables/useSiteBlocked'

const route = useRoute()

// 切换路由时清空提示，避免上一次的关闭状态残留到新页面
watch(
  () => route.fullPath,
  () => clearBlocked()
)
</script>
