import {createI18n} from 'vue-i18n'
import yaml from 'js-yaml'
import zhCNRaw from '../../../i18n/zh-CN.yaml?raw'
import enUSRaw from '../../../i18n/en-US.yaml?raw'

export type SupportedLocale = 'zh-CN' | 'en-US'

const STORAGE_KEY = 'locale'

const messages = {
    'zh-CN': yaml.load(zhCNRaw) as Record<string, string>,
    'en-US': yaml.load(enUSRaw) as Record<string, string>,
}

function initialLocale(): SupportedLocale {
    const saved = localStorage.getItem(STORAGE_KEY)
    return saved === 'zh-CN' || saved === 'en-US' ? saved : 'zh-CN'
}

export const i18n = createI18n({
    legacy: false,
    locale: initialLocale(),
    fallbackLocale: 'zh-CN',
    messages,
})

export function setLocale(locale: SupportedLocale) {
    i18n.global.locale.value = locale
    localStorage.setItem(STORAGE_KEY, locale)
}

export function currentLocale(): SupportedLocale {
    return i18n.global.locale.value as SupportedLocale
}
