import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import en from './en'
import tr from './tr'

const STORAGE_KEY = 'doxweld_lang'
const DICTIONARIES = { tr, en }

function getInitialLang() {
  try {
    const saved = localStorage.getItem(STORAGE_KEY)
    if (saved === 'en' || saved === 'tr') {
      return saved
    }
  } catch {
  }
  return 'tr'
}

function lookupPath(obj, path) {
  const parts = path.split('.')
  let current = obj
  for (const part of parts) {
    if (current && typeof current === 'object' && part in current) {
      current = current[part]
    } else {
      return undefined
    }
  }
  return current
}

function interpolate(template, vars) {
  if (typeof template !== 'string' || !vars) {
    return template
  }
  return template.replace(/\{(\w+)\}/g, (_, key) =>
    key in vars && vars[key] !== undefined && vars[key] !== null ? String(vars[key]) : `{${key}}`,
  )
}

const I18nContext = createContext(null)

export function I18nProvider({ children }) {
  const [lang, setLangState] = useState(getInitialLang)

  useEffect(() => {
    document.documentElement.lang = lang
    try {
      localStorage.setItem(STORAGE_KEY, lang)
    } catch {
    }
  }, [lang])

  const setLang = useCallback((nextLang) => {
    if (nextLang === 'tr' || nextLang === 'en') {
      setLangState(nextLang)
    }
  }, [])

  const dict = DICTIONARIES[lang] || tr

  const t = useCallback(
    (key, vars) => {
      const value = lookupPath(dict, key) ?? lookupPath(tr, key) ?? key
      return typeof value === 'string' ? interpolate(value, vars) : value
    },
    [dict],
  )

  const localizeCategory = useCallback(
    (category) => {
      const copy = dict.categories?.[category.id]
      if (!copy) return category
      return {
        ...category,
        title: copy.title || category.title,
        shortTitle: copy.shortTitle || category.shortTitle,
      }
    },
    [dict],
  )

  const localizeTool = useCallback(
    (tool) => {
      const copy = dict.tools?.[tool.id]
      if (!copy) return tool
      const localizedParams = (tool.params || []).map((param) => {
        const paramCopy = copy.params?.[param.name]
        if (!paramCopy) return param
        const nextOptions = param.options
          ? param.options.map((opt) => ({
              ...opt,
              label: paramCopy.options?.[opt.value] || opt.label,
            }))
          : undefined
        return {
          ...param,
          label: paramCopy.label || param.label,
          placeholder: paramCopy.placeholder ?? param.placeholder,
          hint: paramCopy.hint || param.hint || '',
          ...(nextOptions ? { options: nextOptions } : {}),
        }
      })
      return {
        ...tool,
        title: copy.title || tool.title,
        description: copy.description || tool.description,
        actionLabel: copy.actionLabel || tool.actionLabel || '',
        params: localizedParams,
      }
    },
    [dict],
  )

  const formatTime = useCallback(
    (isoString) => {
      try {
        return new Date(isoString).toLocaleTimeString(dict.meta.locale, {
          hour: '2-digit',
          minute: '2-digit',
        })
      } catch {
        return ''
      }
    },
    [dict],
  )

  const value = useMemo(
    () => ({
      lang,
      setLang,
      t,
      localizeCategory,
      localizeTool,
      formatTime,
    }),
    [lang, setLang, t, localizeCategory, localizeTool, formatTime],
  )

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>
}

export function useI18n() {
  const ctx = useContext(I18nContext)
  if (!ctx) {
    throw new Error('useI18n must be used inside I18nProvider')
  }
  return ctx
}
