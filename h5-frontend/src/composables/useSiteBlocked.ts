/**
 * 微站不可访问（已下线 / 到期 / 不存在）的全局状态
 *
 * 背景：公开接口在微站下线、未到开放时间、已过结束时间或在线时长到期时会返回 403，
 * 并带上具体提示文案（close_message 或默认文案）。H5 需要把这段文案整页展示，
 * 而不是只弹一个 toast 后留下空白页。
 *
 * 用法：页面加载数据失败时调用 reportBlocked(err)，成功时无需处理（路由切换会自动清空）。
 */
import { ref } from 'vue'

export type BlockedKind = 'closed' | 'notfound' | 'error'

export interface BlockedState {
  kind: BlockedKind
  message: string
}

export const siteBlocked = ref<BlockedState | null>(null)

export function setBlocked(kind: BlockedKind, message: string) {
  siteBlocked.value = { kind, message }
}

export function clearBlocked() {
  siteBlocked.value = null
}

/**
 * 解析接口错误：
 * - 微站整体不可访问（下线 / 到期 / 未开放 / 不存在，后端带 X-Site-Closed 头）→ 整页提示
 * - 其余错误返回 false，由调用方自行 toast（例如「无权访问此模块」「账号已被禁用」）
 */
export function reportBlocked(err: any): boolean {
  const headers = err?.response?.headers || {}
  const closedFlag =
    headers['x-site-closed'] ?? headers['X-Site-Closed'] ?? (typeof headers.get === 'function' ? headers.get('x-site-closed') : undefined)
  if (!closedFlag) return false

  const status = err?.response?.status
  const detail: string = err?.response?.data?.detail || ''
  if (status === 404) {
    setBlocked('notfound', detail || '内容不存在或已下线')
    return true
  }
  setBlocked('closed', detail || '页面暂不可访问')
  return true
}
