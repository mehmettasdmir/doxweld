async function fetchWithTimeout(url, options = {}, timeoutMs = 15000) {
  const controller = new AbortController()
  const externalSignal = options.signal
  const onExternalAbort = () => controller.abort()
  if (externalSignal) {
    if (externalSignal.aborted) {
      controller.abort()
    } else {
      externalSignal.addEventListener('abort', onExternalAbort, { once: true })
    }
  }
  const timer = setTimeout(() => controller.abort(), timeoutMs)
  try {
    return await fetch(url, { ...options, signal: controller.signal })
  } finally {
    clearTimeout(timer)
    if (externalSignal) {
      externalSignal.removeEventListener('abort', onExternalAbort)
    }
  }
}

export async function fetchHealth(refresh = false) {
  const url = refresh ? '/api/health?refresh=true' : '/api/health'
  const response = await fetchWithTimeout(url, {}, 12000)
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`)
  }
  return response.json()
}

function parseFilename(contentDisposition, fallbackName = 'doxweld-output') {
  if (!contentDisposition) {
    return fallbackName
  }
  const utf8Match = contentDisposition.match(/filename\*=UTF-8''([^;]+)/i)
  if (utf8Match && utf8Match[1]) {
    try {
      return decodeURIComponent(utf8Match[1].trim())
    } catch {
      return utf8Match[1].trim()
    }
  }
  const basicMatch = contentDisposition.match(/filename="?([^";]+)"?/i)
  if (basicMatch && basicMatch[1]) {
    return basicMatch[1].trim()
  }
  return fallbackName
}

function safeDecodeHeader(value) {
  if (!value) {
    return null
  }
  try {
    return decodeURIComponent(value)
  } catch {
    return value
  }
}

const DEFAULT_FIELD_LABELS = {
  user_password: 'Açılış Şifresi',
  owner_password: 'Yönetici Şifresi',
  password: 'PDF Şifresi',
  pages: 'Sayfalar',
  ranges: 'Sayfa Aralıkları',
  dpi: 'Çözünürlük (DPI)',
  quality: 'Kalite',
  angle: 'Döndürme Açısı',
  file: 'Dosya',
  files: 'Dosyalar',
  areas: 'Alan Koordinatları',
  keywords: 'Anahtar Kelimeler',
  html_content: 'HTML İçeriği',
}

function formatErrorDetail(detail, fallbackMessage, fieldLabels = DEFAULT_FIELD_LABELS) {
  if (!detail) {
    return fallbackMessage
  }
  if (typeof detail === 'string') {
    return detail
  }
  if (Array.isArray(detail)) {
    const parts = detail
      .map((item) => {
        if (typeof item === 'string') return item
        const rawKey = Array.isArray(item?.loc)
          ? item.loc.filter((p) => p !== 'body').slice(-1)[0]
          : ''
        const loc = rawKey ? fieldLabels[rawKey] || DEFAULT_FIELD_LABELS[rawKey] || rawKey : ''
        const msg = item?.msg || JSON.stringify(item)
        return loc ? `${loc}: ${msg}` : msg
      })
      .filter(Boolean)
    return parts.length > 0 ? parts.join(' | ') : fallbackMessage
  }
  try {
    return JSON.stringify(detail)
  } catch {
    return fallbackMessage
  }
}

export function submitToolForm(endpoint, formData, onProgress, signal, messages = {}) {
  const fieldLabels = messages.fieldLabels || DEFAULT_FIELD_LABELS
  const preparingText = messages.preparing || 'Dosya yerel olarak hazırlanıyor...'
  const processingText = messages.processing || 'İşlem yürütülüyor...'
  const savingText = messages.saving || 'Kaydediliyor...'
  const failedHttp =
    messages.failedHttp || ((status) => `İşlem başarısız oldu (HTTP ${status})`)
  const unreachableText =
    messages.unreachable ||
    'Yerel işlem motoruna ulaşılamadı. Uygulamayı yeniden başlatın veya motor durumunu yenileyin.'
  const timeoutText =
    messages.timeout ||
    'İşlem zaman aşımına uğradı. Daha küçük bir dosya ile tekrar deneyin.'

  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    xhr.open('POST', endpoint)
    xhr.responseType = 'blob'
    xhr.timeout = 180000

    const handleAbort = () => xhr.abort()
    if (signal) {
      if (signal.aborted) {
        reject(new DOMException('Aborted', 'AbortError'))
        return
      }
      signal.addEventListener('abort', handleAbort, { once: true })
    }

    const cleanup = () => {
      if (signal) {
        signal.removeEventListener('abort', handleAbort)
      }
    }

    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable && typeof onProgress === 'function') {
        const percent = Math.round((event.loaded / event.total) * 70)
        onProgress(percent, preparingText, 'upload')
      }
    }

    xhr.upload.onload = () => {
      if (typeof onProgress === 'function') {
        onProgress(85, processingText, 'processing')
      }
    }

    xhr.onload = async () => {
      cleanup()
      if (xhr.status >= 200 && xhr.status < 300) {
        const blob = xhr.response
        const filename = parseFilename(xhr.getResponseHeader('Content-Disposition'))
        const notice = safeDecodeHeader(xhr.getResponseHeader('X-Doxweld-Notice'))
        const count = xhr.getResponseHeader('X-Doxweld-Count')
        if (typeof onProgress === 'function') {
          onProgress(95, savingText, 'saving')
        }
        resolve({ blob, filename, notice, count })
        return
      }
      let message = failedHttp(xhr.status)
      try {
        const text = await xhr.response.text()
        const json = JSON.parse(text)
        message = formatErrorDetail(json.detail, message, fieldLabels)
      } catch {
      }
      reject(new Error(message))
    }

    xhr.onerror = () => {
      cleanup()
      reject(new Error(unreachableText))
    }

    xhr.ontimeout = () => {
      cleanup()
      reject(new Error(timeoutText))
    }

    xhr.onabort = () => {
      cleanup()
      reject(new DOMException('Aborted', 'AbortError'))
    }

    xhr.send(formData)
  })
}

export async function inspectPdf(file) {
  const formData = new FormData()
  formData.append('file', file)
  const response = await fetchWithTimeout('/api/pdf-tools/inspect', {
    method: 'POST',
    body: formData,
  }, 30000)
  if (!response.ok) {
    return null
  }
  return response.json()
}

export async function triggerBlobDownload(blob, filename, messages = {}) {
  const fieldLabels = messages.fieldLabels || DEFAULT_FIELD_LABELS
  const saveFailedHttp =
    messages.saveFailedHttp || ((status) => `Dosya kaydedilemedi (HTTP ${status})`)

  if (window.pywebview?.api?.choose_save_path) {
    const choice = await window.pywebview.api.choose_save_path(filename)
    if (!choice || choice.cancelled || !choice.token) {
      return { saved: false, cancelled: true, path: null }
    }
    const response = await fetch(`/api/desktop/save/${encodeURIComponent(choice.token)}`, {
      method: 'POST',
      body: blob,
      headers: {
        'Content-Type': 'application/octet-stream',
      },
    })
    if (!response.ok) {
      let message = saveFailedHttp(response.status)
      try {
        const errData = await response.json()
        message = formatErrorDetail(errData.detail, message, fieldLabels)
      } catch {
      }
      throw new Error(message)
    }
    const savedInfo = await response.json()
    return { saved: true, cancelled: false, path: savedInfo.path || choice.path || null }
  }

  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
  return { saved: true, cancelled: false, path: null }
}

export async function fetchUpdateConfig() {
  const response = await fetchWithTimeout('/api/updater/config', {}, 10000)
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`)
  }
  return response.json()
}

export async function checkForUpdates() {
  const response = await fetchWithTimeout('/api/updater/check', {}, 20000)
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    throw new Error(data.detail || `HTTP ${response.status}`)
  }
  return data
}

export async function startUpdateDownload() {
  const response = await fetchWithTimeout('/api/updater/download', {
    method: 'POST',
  }, 20000)
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    throw new Error(data.detail || `HTTP ${response.status}`)
  }
  return data
}

export async function fetchUpdateStatus() {
  const response = await fetchWithTimeout('/api/updater/status', {}, 10000)
  if (!response.ok) {
    throw new Error(`HTTP ${response.status}`)
  }
  return response.json()
}

export async function installDownloadedUpdate() {
  const response = await fetchWithTimeout('/api/updater/install', {
    method: 'POST',
  }, 15000)
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    throw new Error(data.detail || `HTTP ${response.status}`)
  }
  return data
}

export async function fetchPdfThumbnails(file, start = 1, limit = 36, width = 200) {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('start', String(start))
  formData.append('limit', String(limit))
  formData.append('width', String(width))
  const response = await fetchWithTimeout('/api/pdf-preview/thumbnails', {
    method: 'POST',
    body: formData,
  }, 45000)
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    throw new Error(data.detail || `HTTP ${response.status}`)
  }
  return data
}

export async function fetchPdfPagePreview(file, page = 1, width = 900, signal) {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('page', String(page))
  formData.append('width', String(width))
  const response = await fetchWithTimeout('/api/pdf-preview/page', {
    method: 'POST',
    body: formData,
    signal,
  }, 30000)
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    throw new Error(data.detail || `HTTP ${response.status}`)
  }
  return data
}

export async function fetchLaunchFiles() {
  const response = await fetch('/api/desktop/launch-files')
  if (!response.ok) {
    return { files: [], toolId: null }
  }
  const data = await response.json().catch(() => ({ files: [], tool_id: null }))
  const items = Array.isArray(data?.files) ? data.files : []
  const loaded = []
  for (const item of items) {
    if (!item?.token || !item?.name) continue
    try {
      const fileResp = await fetch(`/api/desktop/launch-file/${encodeURIComponent(item.token)}`)
      if (!fileResp.ok) continue
      const blob = await fileResp.blob()
      loaded.push(new File([blob], item.name, { type: blob.type || 'application/octet-stream' }))
    } catch {
    }
  }
  return { files: loaded, toolId: data?.tool_id || null }
}

export async function fetchComparePreview(fileA, fileB, signal) {
  const formData = new FormData()
  formData.append('file_a', fileA)
  formData.append('file_b', fileB)
  const response = await fetchWithTimeout('/api/pdf-advanced/compare-preview', {
    method: 'POST',
    body: formData,
    signal,
  }, 60000)
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    throw new Error(data.detail || `HTTP ${response.status}`)
  }
  return data
}

export async function fetchPdfFormFields(file, signal) {
  const formData = new FormData()
  formData.append('file', file)
  const response = await fetchWithTimeout('/api/pdf-advanced/form-fields', {
    method: 'POST',
    body: formData,
    signal,
  }, 30000)
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    throw new Error(data.detail || `HTTP ${response.status}`)
  }
  return data
}

export async function revealSavedFile(path) {
  if (!path) return false
  if (window.pywebview?.api?.reveal_in_explorer) {
    const res = await window.pywebview.api.reveal_in_explorer(path)
    return Boolean(res?.revealed)
  }
  const response = await fetchWithTimeout('/api/desktop/reveal', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ path }),
  }, 10000)
  return response.ok
}
