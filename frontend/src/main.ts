import {createApp} from 'vue'
import {createPinia} from 'pinia'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import './styles/tokens.css'
import './styles/base.css'
import './styles/pages.css'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import App from './App.vue'
import router from './router'
import {registerDirectives} from './directives/permission'
import {i18n} from './i18n'

const app = createApp(App)

for (const [name, component] of Object.entries(ElementPlusIconsVue)) {
    app.component(name, component)
}

app.use(createPinia())
app.use(router)
app.use(ElementPlus)
app.use(i18n)
registerDirectives(app)

app.mount('#app')
