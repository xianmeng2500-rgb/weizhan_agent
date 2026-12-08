import { createApp } from 'vue'
import { createPinia } from 'pinia'
import dayjs from 'dayjs'
import 'dayjs/locale/zh-cn'
import ElementPlus from 'element-plus'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import 'element-plus/dist/index.css'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import '@wangeditor/editor/dist/css/style.css'
import App from './App.vue'
import router from './router'
import './style.css'

// 日期格式化同步使用中文（月份/星期等），避免个别组件绕过语言包显示英文
dayjs.locale('zh-cn')

const app = createApp(App)
app.use(createPinia())
app.use(router)
// 全局中文语言包：分页 / 日期选择器 / 颜色选择器 / 确认弹窗等内置文案统一为中文
app.use(ElementPlus, { locale: zhCn })
for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component)
}
app.mount('#app')
