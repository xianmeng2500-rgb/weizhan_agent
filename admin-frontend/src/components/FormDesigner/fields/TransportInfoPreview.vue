<template>
  <div class="transport-info-preview">
    <!-- 去程信息 -->
    <div v-if="field.props?.showDeparture !== false" class="transport-section">
      <div class="section-label">
        <el-icon><Position /></el-icon>
        <span>去程信息</span>
      </div>
      <el-select disabled placeholder="选择去程方式" size="small" style="width: 100%; margin-bottom: 8px">
        <el-option v-for="opt in departureOptions" :key="opt.label" :label="opt.label" :value="opt.label" />
      </el-select>
      <el-input v-if="departureShowNumber" disabled placeholder="航班/车次号" size="small" />
    </div>

    <!-- 回程信息 -->
    <div v-if="field.props?.showReturn !== false" class="transport-section">
      <div class="section-label">
        <el-icon><Position /></el-icon>
        <span>回程信息</span>
      </div>
      <el-select disabled placeholder="选择回程方式" size="small" style="width: 100%; margin-bottom: 8px">
        <el-option v-for="opt in returnOptions" :key="opt.label" :label="opt.label" :value="opt.label" />
      </el-select>
      <el-input v-if="returnShowNumber" disabled placeholder="航班/车次号" size="small" />
    </div>

    <!-- 备注 -->
    <div v-if="field.props?.showRemark !== false" class="transport-section">
      <div class="section-label">
        <el-icon><EditPen /></el-icon>
        <span>备注</span>
      </div>
      <el-input disabled type="textarea" :rows="2" placeholder="备注信息" size="small" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Position, EditPen } from '@element-plus/icons-vue'
import { getTransportOptions } from '../fieldRegistry'
import type { FormField } from '../types'

const props = defineProps<{
  field: FormField
}>()

const departureOptions = computed(() => getTransportOptions(props.field.props, 'departure'))
const returnOptions = computed(() => getTransportOptions(props.field.props, 'return'))

// 只要有一个方式需要填写就显示号码框；全部隐藏时画布预览也不再展示
const departureShowNumber = computed(() => departureOptions.value.some((o) => o.showNumber))
const returnShowNumber = computed(() => returnOptions.value.some((o) => o.showNumber))
</script>

<style scoped>
.transport-info-preview {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.transport-section {
  background: #f8f9fb;
  border-radius: 6px;
  padding: 10px;
  border: 1px solid #ebeef5;
}

.section-label {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  font-weight: 600;
  color: #606266;
  margin-bottom: 8px;
}

.section-label .el-icon {
  font-size: 13px;
  color: #409eff;
}
</style>
