<template>
  <div class="system-config" v-loading="loading">
    <el-alert
      title="系统配置仅对超级管理员开放"
      type="warning"
      :closable="false"
      show-icon
      class="page-alert"
    />

    <el-form label-position="top" class="config-form">
      <el-card shadow="never" class="config-card">
        <template #header><div class="card-title">移动端 H5 域名</div></template>
        <el-form-item label="H5 对外访问域名">
          <el-input v-model="form.h5_domain" placeholder="例如：https://m.example.com" />
          <div class="form-hint">用于生成后台“预览”链接及微信分享链接，请填写协议和域名，不要填写末尾斜杠。</div>
        </el-form-item>
      </el-card>

      <el-card shadow="never" class="config-card">
        <template #header><div class="card-title">微信分享</div></template>
        <el-form-item label="启用微信分享">
          <el-switch v-model="form.wechat_share_enabled" active-text="已启用" inactive-text="未启用" />
        </el-form-item>
        <div v-if="form.wechat_share_enabled" class="config-grid">
          <el-form-item label="微信 AppID">
            <el-input v-model="form.wechat_app_id" placeholder="请输入公众号 AppID" />
          </el-form-item>
          <el-form-item :label="`微信 AppSecret${form.wechat_app_secret_configured ? '（已配置，留空不修改）' : ''}`">
            <el-input v-model="form.wechat_app_secret" type="password" show-password placeholder="请输入或更新 AppSecret" />
          </el-form-item>
        </div>
        <div class="form-hint">单个微站的分享图标、标题和副标题请在“微站编辑”中配置；此处仅配置全局微信接入参数。</div>
      </el-card>

      <el-card shadow="never" class="config-card">
        <template #header><div class="card-title">阿里云 OSS</div></template>
        <div class="config-grid">
          <el-form-item label="AccessKey ID">
            <el-input v-model="form.oss_access_key_id" placeholder="请输入 AccessKey ID" />
          </el-form-item>
          <el-form-item :label="`AccessKey Secret${form.oss_access_key_secret_configured ? '（已配置，留空不修改）' : ''}`">
            <el-input v-model="form.oss_access_key_secret" type="password" show-password placeholder="请输入或更新 AccessKey Secret" />
          </el-form-item>
          <el-form-item label="Bucket 名称">
            <el-input v-model="form.oss_bucket_name" placeholder="例如：weizhan-assets" />
          </el-form-item>
          <el-form-item label="Endpoint">
            <el-input v-model="form.oss_endpoint" placeholder="例如：oss-cn-shanghai.aliyuncs.com" />
          </el-form-item>
          <el-form-item label="自定义访问域名">
            <el-input v-model="form.oss_custom_domain" placeholder="可选，例如：https://cdn.example.com" />
          </el-form-item>
        </div>
        <div class="form-hint">完整配置后，新上传的图片将优先存入 OSS；未完整配置时自动使用本地存储。密钥不会回显。</div>
      </el-card>

      <el-card shadow="never" class="config-card">
        <template #header>
          <div class="card-header"><span class="card-title">本地图标库</span><el-button type="primary" size="small" @click="addIcon">添加图标</el-button></div>
        </template>
        <div v-if="form.local_icon_library.length" class="icon-list">
          <div v-for="(icon, index) in form.local_icon_library" :key="index" class="icon-row">
            <el-image :src="icon.url" fit="cover" class="icon-preview"><template #error><span>图标</span></template></el-image>
            <el-input v-model="icon.name" placeholder="图标名称" />
            <el-input v-model="icon.url" placeholder="图标 URL" />
            <el-button link type="danger" @click="removeIcon(index)">删除</el-button>
          </div>
        </div>
        <el-empty v-else description="暂无本地图标，可添加图标名称和图片地址" :image-size="72" />
        <div class="form-hint">图标库用于集中维护可复用图标资源；保存后后续可在按钮图标选择器中扩展调用。</div>
      </el-card>

      <el-card shadow="never" class="config-card">
        <template #header><div class="card-title">AI 生图</div></template>
        <div class="config-grid">
          <el-form-item label="服务商">
            <el-select v-model="form.ai_provider" style="width: 100%">
              <el-option label="通义万相（阿里云百炼 DashScope）" value="dashscope" />
            </el-select>
          </el-form-item>
          <el-form-item label="生图模型">
            <el-select v-model="form.ai_image_model" style="width: 100%" allow-create filterable>
              <el-option label="wan2.2-t2i-flash（文生图·极速，推荐）" value="wan2.2-t2i-flash" />
              <el-option label="wan2.2-t2i-plus（文生图·专业）" value="wan2.2-t2i-plus" />
              <el-option label="wan2.6-t2i（文生图·最新，尺寸有限制）" value="wan2.6-t2i" />
              <el-option label="wanx2.1-t2i-turbo（文生图·快速）" value="wanx2.1-t2i-turbo" />
              <el-option label="wanx2.1-t2i-plus（文生图·增强）" value="wanx2.1-t2i-plus" />
            </el-select>
          </el-form-item>
          <el-form-item :label="`DashScope API Key${form.ai_api_key_configured ? '（已配置，留空不修改）' : ''}`" class="span-2">
            <el-input v-model="form.ai_api_key" type="password" show-password placeholder="请输入或更新 API Key（sk- 开头）" />
          </el-form-item>
        </div>
        <div class="form-hint">
          在阿里云百炼控制台（bailian.console.aliyun.com）创建 API Key。配置后「AI 生图」模块即可输入提示词生成微站图片与图标。密钥不会回显。若生成报「Model not exist」，请在控制台开通所选模型，并确认 API Key 地域与模型地域一致。
        </div>
      </el-card>

      <el-card shadow="never" class="config-card">
        <template #header><div class="card-title">站点容量限制</div></template>
        <div class="config-grid">
          <el-form-item label="单个微站登录账号数上限">
            <el-input-number v-model="form.max_accounts_per_site" :min="1" :max="100000" controls-position="right" style="width: 100%" />
          </el-form-item>
          <el-form-item label="单个微站报名人数上限">
            <el-input-number v-model="form.max_submissions_per_site" :min="1" :max="100000" controls-position="right" style="width: 100%" />
          </el-form-item>
        </div>
        <div class="form-hint">
          每个微站的需登录账号数、报名总人数均不得超过此上限（默认 2000）。账号由后台创建/导入、报名由 H5 端提交时校验，超限将无法继续创建账号或提交报名。
        </div>
      </el-card>

      <el-card shadow="never" class="config-card">
        <template #header><div class="card-title">邮箱注册 / 验证码登录</div></template>
        <div class="config-grid">
          <el-form-item label="开放邮箱自助注册">
            <el-switch v-model="form.self_register_enabled" />
          </el-form-item>
          <el-form-item label="邮件服务商">
            <el-select v-model="form.mail_provider" style="width: 100%">
              <el-option label="调试模式（不发真实邮件）" value="debug" />
              <el-option label="SMTP 邮件" value="smtp" />
            </el-select>
          </el-form-item>
          <el-form-item label="SMTP 主机">
            <el-input v-model="form.smtp_host" placeholder="如 smtp.qq.com / smtp.163.com" :disabled="form.mail_provider !== 'smtp'" />
          </el-form-item>
          <el-form-item label="SMTP 端口">
            <el-input-number v-model="form.smtp_port" :min="1" :max="65535" controls-position="right" style="width: 100%" :disabled="form.mail_provider !== 'smtp'" />
          </el-form-item>
          <el-form-item label="SMTP 账号">
            <el-input v-model="form.smtp_user" placeholder="发件邮箱地址" :disabled="form.mail_provider !== 'smtp'" />
          </el-form-item>
          <el-form-item :label="`SMTP 密码/授权码${form.smtp_password_configured ? '（已配置，留空不修改）' : ''}`">
            <el-input v-model="form.smtp_password" type="password" show-password placeholder="邮箱授权码，非登录密码" :disabled="form.mail_provider !== 'smtp'" />
          </el-form-item>
          <el-form-item label="发件人地址">
            <el-input v-model="form.smtp_from" placeholder="留空则使用 SMTP 账号" :disabled="form.mail_provider !== 'smtp'" />
          </el-form-item>
          <el-form-item label="SSL 连接">
            <el-switch v-model="form.smtp_use_ssl" :disabled="form.mail_provider !== 'smtp'" />
            <span class="form-hint inline">开启=SSL(465)，关闭=STARTTLS(587)</span>
          </el-form-item>
          <el-form-item label="调试模式返回验证码" class="span-2">
            <el-switch v-model="form.mail_debug_expose_code" />
            <span class="form-hint inline">仅 debug 模式生效，验证码会直接显示在页面上，方便未配邮箱时测试</span>
          </el-form-item>
        </div>
        <el-alert type="warning" :closable="false" show-icon class="mail-warning" v-if="form.mail_provider === 'debug'">
          <template #title>当前为调试模式，未发送真实邮件。正式对外前请切换为 SMTP 并关闭「调试模式返回验证码」，否则任何人都能获取他人邮箱的验证码。</template>
        </el-alert>
        <div class="form-hint">
          自助注册用户默认角色为 admin（可创建微站、管理自己的子账号）。注册成功后按下方「新用户注册赠送」配置发放体验权益，可在会员中心查看；注册后可选用密码登录，也可始终用邮箱验证码登录。
        </div>
      </el-card>

      <el-card shadow="never" class="config-card">
        <template #header><div class="card-title">新用户注册赠送</div></template>
        <div class="config-grid">
          <el-form-item label="启用新手体验包">
            <el-switch v-model="form.register_gift_enabled" active-text="已启用" inactive-text="未启用" />
          </el-form-item>
          <el-form-item label="赠送上线额度（次）">
            <el-input-number v-model="form.register_gift_credit_quantity" :min="0" :max="50" controls-position="right" style="width: 100%" :disabled="!form.register_gift_enabled" />
          </el-form-item>
          <el-form-item label="赠送体验会员（天）">
            <el-input-number v-model="form.register_gift_membership_days" :min="0" :max="365" controls-position="right" style="width: 100%" :disabled="!form.register_gift_enabled" />
          </el-form-item>
        </div>
        <div class="form-hint">
          仅对邮箱自助注册的新账号生效，超管在后台手动创建的账号不赠送；每个账号仅赠送一次（按流水去重）。体验会员用于解锁建站，上线额度在每次「上线」时消耗 1 个、有效期 365 天。关闭开关或填 0 即停止赠送，已发放的权益不受影响。赠送不扣钱包余额、不参与分销返佣。
        </div>
      </el-card>

      <div class="actions"><el-button type="primary" :loading="saving" @click="save">保存配置</el-button></div>
    </el-form>
  </div>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api'

interface LocalIcon { name: string; url: string }

const loading = ref(false)
const saving = ref(false)
const form = reactive({
  h5_domain: '',
  wechat_share_enabled: false,
  wechat_app_id: '',
  wechat_app_secret: '',
  wechat_app_secret_configured: false,
  oss_access_key_id: '',
  oss_access_key_secret: '',
  oss_access_key_secret_configured: false,
  oss_bucket_name: '',
  oss_endpoint: '',
  oss_custom_domain: '',
  local_icon_library: [] as LocalIcon[],
  ai_provider: 'dashscope',
  ai_api_key: '',
  ai_api_key_configured: false,
  ai_image_model: 'wan2.2-t2i-flash',
  max_accounts_per_site: 2000,
  max_submissions_per_site: 2000,
  self_register_enabled: true,
  register_gift_enabled: true,
  register_gift_credit_quantity: 1,
  register_gift_membership_days: 7,
  mail_provider: 'debug',
  smtp_host: '',
  smtp_port: 465,
  smtp_user: '',
  smtp_password: '',
  smtp_password_configured: false,
  smtp_from: '',
  smtp_use_ssl: true,
  mail_debug_expose_code: true,
})

async function load() {
  loading.value = true
  try {
    const data: any = await api.get('/system-config')
    Object.assign(form, data, {
      wechat_app_secret: '',
      oss_access_key_secret: '',
      ai_api_key: '',
      smtp_password: '',
      local_icon_library: Array.isArray(data.local_icon_library) ? data.local_icon_library : [],
    })
  } finally {
    loading.value = false
  }
}

function addIcon() { form.local_icon_library.push({ name: '', url: '' }) }
function removeIcon(index: number) { form.local_icon_library.splice(index, 1) }

async function save() {
  saving.value = true
  try {
    await api.put('/system-config', {
      h5_domain: form.h5_domain,
      wechat_share_enabled: form.wechat_share_enabled,
      wechat_app_id: form.wechat_app_id,
      wechat_app_secret: form.wechat_app_secret || undefined,
      oss_access_key_id: form.oss_access_key_id,
      oss_access_key_secret: form.oss_access_key_secret || undefined,
      oss_bucket_name: form.oss_bucket_name,
      oss_endpoint: form.oss_endpoint,
      oss_custom_domain: form.oss_custom_domain,
      local_icon_library: form.local_icon_library.filter((icon) => icon.name || icon.url),
      ai_provider: form.ai_provider,
      ai_api_key: form.ai_api_key || undefined,
      ai_image_model: form.ai_image_model,
      max_accounts_per_site: form.max_accounts_per_site,
      max_submissions_per_site: form.max_submissions_per_site,
      self_register_enabled: form.self_register_enabled,
      register_gift_enabled: form.register_gift_enabled,
      register_gift_credit_quantity: form.register_gift_credit_quantity,
      register_gift_membership_days: form.register_gift_membership_days,
      mail_provider: form.mail_provider,
      smtp_host: form.smtp_host,
      smtp_port: form.smtp_port,
      smtp_user: form.smtp_user,
      smtp_password: form.smtp_password || undefined,
      smtp_from: form.smtp_from,
      smtp_use_ssl: form.smtp_use_ssl,
      mail_debug_expose_code: form.mail_debug_expose_code,
    })
    ElMessage.success('管理员配置已保存')
    await load()
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.system-config { max-width: 960px; margin: 0 auto; }
.page-alert { margin-bottom: 16px; }
.config-form { display: flex; flex-direction: column; gap: 16px; }
.config-card { border-radius: 4px; }
.card-title { font-size: 15px; font-weight: 600; color: #303133; display: flex; align-items: center; gap: 6px; }
.card-header { display: flex; align-items: center; justify-content: space-between; }
.config-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 16px; }
.config-grid .span-2 { grid-column: 1 / -1; }
.form-hint { margin-top: -6px; color: #909399; font-size: 12px; line-height: 1.6; }
.form-hint.inline { margin: 0 0 0 10px; }
.mail-warning { margin-bottom: 8px; }
.icon-list { display: flex; flex-direction: column; gap: 10px; }
.icon-row { display: grid; grid-template-columns: 44px minmax(120px, 0.6fr) minmax(180px, 1.4fr) auto; align-items: center; gap: 10px; }
.icon-preview { width: 40px; height: 40px; border: 1px solid #ebeef5; border-radius: 6px; color: #909399; font-size: 11px; }
.actions { display: flex; justify-content: flex-end; padding: 4px 0 20px; }
@media (max-width: 760px) { .config-grid { grid-template-columns: 1fr; } .icon-row { grid-template-columns: 40px 1fr auto; } .icon-row .el-input:nth-of-type(2) { grid-column: 2 / 4; } }
</style>
