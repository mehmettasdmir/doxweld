import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Download,
  FileText,
  FolderOpen,
  Info,
  Loader2,
  Lock,
  RefreshCw,
  Unlock,
  X,
} from 'lucide-react'
import { Suspense, lazy, useEffect, useMemo, useRef, useState } from 'react'
import { inspectPdf, revealSavedFile, submitToolForm, triggerBlobDownload } from '../api/client'
import { useI18n } from '../i18n/I18nContext'
import FileDropzone from './FileDropzone'
import ToolIcon from './ToolIcon'
import ToolParamsForm from './ToolParamsForm'

const PdfThumbnailGrid = lazy(() => import('./PdfThumbnailGrid'))
const VisualRedactCanvas = lazy(() => import('./VisualRedactCanvas'))
const VisualSignCanvas = lazy(() => import('./VisualSignCanvas'))
const PdfCompareViewer = lazy(() => import('./PdfCompareViewer'))
const VisualAnnotateCanvas = lazy(() => import('./VisualAnnotateCanvas'))

const VISUAL_TOOL_IDS = new Set([
  'organize-pdf',
  'redact-pdf',
  'sign-pdf',
  'delete-pages',
  'rotate-pdf',
  'split-pdf',
  'compare-pdf',
  'annotate-pdf',
])

const CHAIN_PDF_TARGETS = [
  'compress-pdf',
  'sign-pdf',
  'protect-pdf',
  'ocr-pdf',
  'pdf-to-word',
]

const DEFAULT_SIGN_STATE = {
  dataUrl: '',
  file: null,
  page: 1,
  x: 0.65,
  y: 0.78,
  width: 0.25,
}

function buildInitialParams(tool) {
  const initial = {}
  for (const param of tool.params || []) {
    initial[param.name] = param.defaultValue ?? ''
  }
  return initial
}

function formatBytes(bytes) {
  if (!Number.isFinite(bytes) || bytes < 0) return ''
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

function buildSizeSummary(inputBytes, outputBytes) {
  if (!outputBytes) return ''
  if (inputBytes > 0 && outputBytes < inputBytes) {
    const savedPct = Math.round(((inputBytes - outputBytes) / inputBytes) * 100)
    return savedPct > 0
      ? `${formatBytes(inputBytes)} → ${formatBytes(outputBytes)} (-%${savedPct})`
      : `${formatBytes(outputBytes)}`
  }
  return formatBytes(outputBytes)
}

function validatePageSpec(spec, maxPages, allowAll, forbidDeleteAll, t) {
  const trimmed = String(spec || '').trim()
  if (!trimmed) {
    return t('validation.pageRequired')
  }
  if (allowAll && trimmed.toLowerCase() === 'all') {
    return null
  }
  const selected = new Set()
  const parts = trimmed.split(',')
  for (const rawPart of parts) {
    const token = rawPart.trim()
    if (!token) continue
    if (token.includes('-')) {
      const bounds = token.split('-')
      if (
        bounds.length !== 2 ||
        !/^\d+$/.test(bounds[0].trim()) ||
        !/^\d+$/.test(bounds[1].trim())
      ) {
        return t('validation.invalidPageRange', { token })
      }
      const start = Number(bounds[0].trim())
      const end = Number(bounds[1].trim())
      if (start < 1 || end < start) {
        return t('validation.invalidPageOrder', { token })
      }
      if (maxPages && end > maxPages) {
        return t('validation.pageOutOfBounds', { max: maxPages, token })
      }
      for (let i = start; i <= end; i += 1) selected.add(i)
    } else if (/^\d+$/.test(token)) {
      const num = Number(token)
      if (num < 1) {
        return t('validation.pageMinOne', { token })
      }
      if (maxPages && num > maxPages) {
        return t('validation.pageOutOfBounds', { max: maxPages, token })
      }
      selected.add(num)
    } else {
      return t('validation.invalidPageToken', { token })
    }
  }
  if (selected.size === 0) {
    return t('validation.pageEmpty')
  }
  if (forbidDeleteAll && maxPages && selected.size >= maxPages) {
    return t('validation.cannotDeleteAllPages')
  }
  return null
}

function validateAreasJson(raw, t) {
  let parsed
  try {
    parsed = JSON.parse(raw)
  } catch {
    return t('validation.areasInvalidJson')
  }
  if (!Array.isArray(parsed) || parsed.length === 0) {
    return t('validation.areasNotArray')
  }
  for (const item of parsed) {
    if (!item || typeof item !== 'object' || Array.isArray(item)) {
      return t('validation.areasItemObject')
    }
    if (!Number.isInteger(item.page) || item.page < 0) {
      return t('validation.areasInvalidPage')
    }
    for (const key of ['x0', 'y0', 'x1', 'y1']) {
      if (typeof item[key] !== 'number' || !Number.isFinite(item[key])) {
        return t('validation.areasInvalidCoord', { key })
      }
    }
  }
  return null
}

export default function ToolModal({
  tool,
  allTools = [],
  health,
  initialFiles = [],
  onJobComplete,
  onRefreshHealth,
  onSwitchTool,
  onContinueWithFile,
  onClose,
}) {
  const { t } = useI18n()
  const [files, setFilesState] = useState(() => initialFiles)
  const [paramValues, setParamValues] = useState(() => buildInitialParams(tool))
  const [fieldErrors, setFieldErrors] = useState({})
  const [pdfInfo, setPdfInfo] = useState(null)
  const [inspecting, setInspecting] = useState(false)
  const [inspectError, setInspectError] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [saving, setSaving] = useState(false)
  const [progress, setProgress] = useState(0)
  const [phase, setPhase] = useState('idle')
  const [elapsedSec, setElapsedSec] = useState(0)
  const [statusText, setStatusText] = useState('')
  const [error, setError] = useState(null)
  const [result, setResult] = useState(null)
  const [organizePlan, setOrganizePlan] = useState([])
  const [signState, setSignState] = useState(DEFAULT_SIGN_STATE)
  const [annotations, setAnnotations] = useState([])
  const [formValues, setFormValues] = useState({})
  const [flattenForms, setFlattenForms] = useState(false)
  const submittingRef = useRef(false)
  const savingRef = useRef(false)
  const abortControllerRef = useRef(null)
  const backdropMouseDownRef = useRef(false)
  const dialogRef = useRef(null)
  const previousFocusRef = useRef(null)

  useEffect(() => {
    previousFocusRef.current = document.activeElement
    const prevOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    dialogRef.current?.focus()
    return () => {
      document.body.style.overflow = prevOverflow
      if (previousFocusRef.current && previousFocusRef.current.isConnected) {
        previousFocusRef.current.focus?.()
      }
      if (abortControllerRef.current) {
        abortControllerRef.current.abort()
      }
    }
  }, [])

  useEffect(() => {
    if (phase !== 'processing') {
      setElapsedSec(0)
      return undefined
    }
    const timer = setInterval(() => {
      setElapsedSec((prev) => prev + 1)
    }, 1000)
    return () => clearInterval(timer)
  }, [phase])

  useEffect(() => {
    let active = true
    setPdfInfo(null)
    setInspectError(false)
    if (files.length === 1 && files[0].name.toLowerCase().endsWith('.pdf')) {
      setInspecting(true)
      inspectPdf(files[0])
        .then((info) => {
          if (!active) return
          if (!info || info.corrupt || (!info.encrypted && info.pages == null)) {
            setInspectError(true)
          } else {
            setPdfInfo(info)
          }
        })
        .catch(() => {
          if (!active) return
          setInspectError(true)
        })
        .finally(() => {
          if (active) setInspecting(false)
        })
    } else {
      setInspecting(false)
    }
    return () => {
      active = false
    }
  }, [files])

  useEffect(() => {
    const focusableSelector =
      'button:not(:disabled), [href], input:not(:disabled):not([type="hidden"]), select:not(:disabled), textarea:not(:disabled), [tabindex]:not([tabindex="-1"])'
    function handleKey(event) {
      if (event.key === 'Escape') {
        if (submittingRef.current) {
          abortControllerRef.current?.abort()
        } else if (!savingRef.current) {
          onClose()
        }
        return
      }
      if (event.key === 'Tab' && dialogRef.current) {
        const focusable = Array.from(dialogRef.current.querySelectorAll(focusableSelector)).filter(
          (el) => el.offsetParent !== null,
        )
        if (focusable.length === 0) {
          event.preventDefault()
          dialogRef.current.focus()
          return
        }
        const first = focusable[0]
        const last = focusable[focusable.length - 1]
        if (event.shiftKey && (document.activeElement === first || document.activeElement === dialogRef.current)) {
          event.preventDefault()
          last.focus()
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault()
          first.focus()
        }
      }
    }
    window.addEventListener('keydown', handleKey)
    return () => window.removeEventListener('keydown', handleKey)
  }, [onClose])

  const externalTools = health?.external_tools || {}
  const missingRequired =
    tool.requiresTool && health && !externalTools[tool.requiresTool]?.available
  const isOfficeOptional = tool.optionalTool === 'office'
  const missingOptionalOffice =
    isOfficeOptional &&
    health &&
    !externalTools.libreoffice?.available &&
    !externalTools.ms_office?.available
  const missingOptional =
    !isOfficeOptional &&
    tool.optionalTool &&
    health &&
    !externalTools[tool.optionalTool]?.available
  const blockedByEncryption = Boolean(pdfInfo?.encrypted && tool.id !== 'unlock-pdf')

  const requiredLabel =
    tool.requiresTool === 'libreoffice' ? 'LibreOffice (soffice)' : 'Ghostscript (gs)'
  const optionalLabel =
    tool.optionalTool === 'libreoffice' ? 'LibreOffice (soffice)' : 'Ghostscript (gs)'

  const dynamicOptions = useMemo(() => {
    if (tool.id !== 'general-converter' || files.length === 0) {
      return {}
    }
    const targetParam = (tool.params || []).find((p) => p.name === 'target_format')
    if (!targetParam) return {}
    const isPdf = files[0].name.toLowerCase().endsWith('.pdf')
    if (isPdf) {
      return {
        target_format: targetParam.options.filter((opt) => opt.value !== 'pdf'),
      }
    }
    return {
      target_format: [{ value: 'pdf', label: 'PDF' }],
    }
  }, [tool, files])

  useEffect(() => {
    if (tool.id !== 'general-converter' || !dynamicOptions.target_format) {
      return
    }
    const allowed = dynamicOptions.target_format.map((opt) => opt.value)
    if (!allowed.includes(paramValues.target_format)) {
      setParamValues((prev) => ({ ...prev, target_format: allowed[0] }))
    }
  }, [tool.id, dynamicOptions, paramValues.target_format])

  function resetRunFeedback() {
    setResult(null)
    setError(null)
    setFieldErrors({})
    setProgress(0)
    setPhase('idle')
    setStatusText('')
  }

  function handleFilesChange(nextFiles) {
    setFilesState(nextFiles)
    setOrganizePlan([])
    setSignState(DEFAULT_SIGN_STATE)
    setAnnotations([])
    setFormValues({})
    setFlattenForms(false)
    resetRunFeedback()
  }

  function updateParam(name, value) {
    setParamValues((prev) => ({ ...prev, [name]: value }))
    setResult(null)
    setError(null)
    setFieldErrors((prev) => {
      if (!prev[name]) return prev
      const next = { ...prev }
      delete next[name]
      return next
    })
    setProgress(0)
    setPhase('idle')
    setStatusText('')
  }

  function handleCancelSubmit() {
    abortControllerRef.current?.abort()
  }

  async function saveResultBlob(res, recordHistory = false) {
    if (savingRef.current) {
      return
    }
    savingRef.current = true
    setSaving(true)
    const apiMessages = {
      fieldLabels: t('fieldLabels'),
      saveFailedHttp: (status) => t('errors.saveFailedHttp', { status }),
    }
    try {
      const saveInfo = await triggerBlobDownload(res.blob, res.filename, apiMessages)
      setResult((prev) =>
        prev
          ? {
              ...prev,
              savedPath: saveInfo?.path || null,
              cancelled: Boolean(saveInfo?.cancelled),
            }
          : prev,
      )
      if (saveInfo?.cancelled) {
        setProgress(0)
        setPhase('idle')
        setStatusText('')
      } else {
        setProgress(100)
        setPhase('done')
        setStatusText(t('progress.done'))
        if (recordHistory && saveInfo?.saved && typeof onJobComplete === 'function') {
          onJobComplete({
            toolId: tool.id,
            toolTitle: tool.title,
            filename: res.filename,
            sizeSummary: res.sizeSummary,
            timestamp: new Date().toISOString(),
          })
        }
      }
      setError(null)
    } catch (saveErr) {
      setError(saveErr.message || t('errors.saveFailed'))
      setProgress(0)
      setPhase('idle')
      setStatusText('')
    } finally {
      savingRef.current = false
      setSaving(false)
    }
  }

  function validateForm() {
    const errors = {}
    const minFiles = tool.minFiles || (tool.fileOptional ? 0 : 1)
    if (files.length < minFiles) {
      return { generalError: t('validation.minFiles', { min: minFiles }), errors }
    }
    if (tool.id === 'html-to-pdf' && files.length === 0 && !String(paramValues.html_content || '').trim()) {
      errors.html_content = t('validation.htmlRequired')
      return { generalError: errors.html_content, errors }
    }

    for (const param of tool.params || []) {
      if (param.showWhen && paramValues[param.showWhen.field] !== param.showWhen.value) {
        continue
      }
      const rawValue = paramValues[param.name]
      if (param.required && String(rawValue ?? '').trim() === '') {
        errors[param.name] = t('validation.requiredField', { label: param.label })
        continue
      }
      if (param.matchesField && rawValue !== paramValues[param.matchesField]) {
        errors[param.name] = t('validation.passwordMismatch')
        continue
      }
      if (param.type === 'number' && rawValue !== '') {
        const numeric = Number(rawValue)
        if (!Number.isFinite(numeric)) {
          errors[param.name] = t('validation.invalidNumber')
          continue
        }
        if (param.min !== undefined && numeric < param.min) {
          errors[param.name] = t('validation.minNumber', { min: param.min })
          continue
        }
        if (param.max !== undefined && numeric > param.max) {
          errors[param.name] = t('validation.maxNumber', { max: param.max })
        }
      }
    }

    if (tool.id === 'delete-pages' && !errors.pages) {
      const msg = validatePageSpec(paramValues.pages, pdfInfo?.pages, false, true, t)
      if (msg) errors.pages = msg
    }

    if (tool.id === 'split-pdf' && paramValues.mode === 'ranges' && !errors.ranges) {
      const msg = validatePageSpec(paramValues.ranges, pdfInfo?.pages, false, false, t)
      if (msg) errors.ranges = msg
    }

    if (tool.id === 'rotate-pdf' && String(paramValues.pages || '').trim() && !errors.pages) {
      const msg = validatePageSpec(paramValues.pages, pdfInfo?.pages, true, false, t)
      if (msg) errors.pages = msg
    }

    if (tool.id === 'redact-pdf') {
      const kw = String(paramValues.keywords || '').trim()
      const rawAreas = String(paramValues.areas || '').trim()
      if (!kw && !rawAreas) {
        errors.keywords = t('validation.redactMissing')
      } else if (rawAreas) {
        const areaErr = validateAreasJson(rawAreas, t)
        if (areaErr) errors.areas = areaErr
      }
    }

    if (tool.id === 'organize-pdf' && organizePlan.length === 0) {
      return { generalError: t('validation.organizeEmpty'), errors }
    }

    if (tool.id === 'sign-pdf' && !signState.file && !signState.dataUrl) {
      return { generalError: t('validation.signRequired'), errors }
    }

    const firstKey = Object.keys(errors)[0]
    return { generalError: firstKey ? errors[firstKey] : null, errors }
  }

  async function handleSubmit(event) {
    event.preventDefault()
    if (submittingRef.current || missingRequired || blockedByEncryption) {
      return
    }
    resetRunFeedback()

    const { generalError, errors } = validateForm()
    if (generalError) {
      setFieldErrors(errors)
      setError(generalError)
      return
    }

    const inputTotalBytes = files.reduce((sum, f) => sum + (f.size || 0), 0)
    const formData = new FormData()
    if (tool.id === 'compare-pdf') {
      formData.append('file_a', files[0])
      formData.append('file_b', files[1])
    } else {
      const fieldName = tool.fileFieldName || 'file'
      if (tool.multiple) {
        for (const file of files) {
          formData.append(fieldName, file)
        }
      } else if (files.length > 0) {
        formData.append(fieldName, files[0])
      }
    }

    for (const param of tool.params || []) {
      if (param.clientOnly) {
        continue
      }
      if (param.showWhen && paramValues[param.showWhen.field] !== param.showWhen.value) {
        continue
      }
      const value = paramValues[param.name]
      if (param.type === 'checkbox') {
        formData.append(param.name, value ? 'true' : 'false')
      } else if (value !== undefined && value !== null && value !== '') {
        formData.append(param.name, String(value))
      }
    }

    if (tool.id === 'organize-pdf') {
      formData.append('plan', JSON.stringify(organizePlan))
    }

    if (tool.id === 'sign-pdf') {
      if (signState.file) {
        formData.append('signature', signState.file)
      } else if (signState.dataUrl) {
        formData.append('signature_data_url', signState.dataUrl)
      }
      formData.append('page', String(signState.page ?? 1))
      formData.append('x', String(signState.x ?? 0.65))
      formData.append('y', String(signState.y ?? 0.78))
      formData.append('width', String(signState.width ?? 0.25))
    }

    if (tool.id === 'annotate-pdf') {
      formData.append('annotations', JSON.stringify(annotations))
      formData.append('form_values', JSON.stringify(formValues))
      formData.append('flatten_forms', flattenForms ? 'true' : 'false')
    }

    const controller = new AbortController()
    abortControllerRef.current = controller
    submittingRef.current = true
    setSubmitting(true)
    setPhase('upload')
    setProgress(5)
    setStatusText(t('progress.starting'))

    const apiMessages = {
      fieldLabels: t('fieldLabels'),
      preparing: t('progress.preparing'),
      processing: t('progress.processing'),
      saving: t('progress.saving'),
      failedHttp: (status) => t('errors.failedHttp', { status }),
      unreachable: t('errors.localEngineUnreachable'),
      timeout: t('errors.timeout'),
    }

    try {
      const response = await submitToolForm(
        tool.endpoint,
        formData,
        (pct, text, nextPhase) => {
          setProgress(pct)
          setStatusText(text)
          if (nextPhase) setPhase(nextPhase)
        },
        controller.signal,
        apiMessages,
      )
      const sizeSummary = buildSizeSummary(inputTotalBytes, response.blob?.size || 0)
      const baseResult = {
        ...response,
        sizeSummary,
        savedPath: null,
        cancelled: false,
      }
      setResult(baseResult)
      await saveResultBlob(baseResult, true)
    } catch (err) {
      if (err?.name === 'AbortError') {
        setError(t('errors.cancelled'))
      } else {
        setError(err.message || t('errors.unexpected'))
      }
      setProgress(0)
      setPhase('idle')
      setStatusText('')
    } finally {
      abortControllerRef.current = null
      submittingRef.current = false
      setSubmitting(false)
    }
  }

  const isZeroRedact = tool.id === 'redact-pdf' && result && Number(result.count) === 0
  const isProcessing = phase === 'processing'
  const submitDisabled = submitting || saving || missingRequired || blockedByEncryption
  const activePdfFile =
    files.length === 1 && files[0].name.toLowerCase().endsWith('.pdf') && !blockedByEncryption
      ? files[0]
      : null
  const isVisualTool =
    (VISUAL_TOOL_IDS.has(tool.id) && Boolean(activePdfFile)) ||
    (tool.id === 'compare-pdf' && files.length >= 2)
  const metaEntries = Object.entries(pdfInfo?.metadata || {})
  const resultIsPdf = Boolean(result?.filename?.toLowerCase().endsWith('.pdf'))
  const chainSuggestions = useMemo(() => {
    if (!result?.blob || !resultIsPdf || allTools.length === 0) return []
    return CHAIN_PDF_TARGETS.filter((id) => id !== tool.id)
      .slice(0, 3)
      .map((id) => allTools.find((entry) => entry.id === id))
      .filter(Boolean)
  }, [result, resultIsPdf, allTools, tool.id])

  function buildOutputFile() {
    if (!result?.blob) return null
    return new File([result.blob], result.filename, {
      type: result.blob.type || 'application/octet-stream',
    })
  }

  async function handleRevealFolder() {
    if (!result?.savedPath) return
    try {
      const ok = await revealSavedFile(result.savedPath)
      if (!ok) {
        setError(t('modal.revealFailed'))
      }
    } catch {
      setError(t('modal.revealFailed'))
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      style={{ backgroundColor: 'var(--backdrop-modal)' }}
      onMouseDown={(e) => {
        backdropMouseDownRef.current = e.target === e.currentTarget
      }}
      onClick={(e) => {
        if (backdropMouseDownRef.current && e.target === e.currentTarget && !submitting && !saving) {
          onClose()
        }
        backdropMouseDownRef.current = false
      }}
    >
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="tool-modal-title"
        aria-describedby="tool-modal-desc"
        tabIndex={-1}
        className={`studio-modal flex max-h-[90vh] w-full flex-col overflow-hidden rounded-[4px] ${
          isVisualTool ? 'max-w-3xl' : 'max-w-xl'
        }`}
      >
        <div className="flex shrink-0 items-start justify-between gap-4 border-b border-[var(--border)] px-4 py-3">
          <div className="flex min-w-0 items-center gap-3">
            <ToolIcon tool={tool} size="sm" />
            <div className="min-w-0">
              <h3 id="tool-modal-title" className="truncate text-[18px] font-semibold text-[var(--text-primary)]">
                {tool.title}
              </h3>
              <p id="tool-modal-desc" className="mt-0.5 text-[13px] text-[var(--text-secondary)]">
                {tool.description}
              </p>
            </div>
          </div>
          <button
            type="button"
            disabled={submitting || saving}
            onClick={onClose}
            aria-label={t('modal.close')}
            className="flex h-8 w-8 shrink-0 items-center justify-center rounded-[4px] border border-[var(--border)] bg-[var(--bg-panel)] text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)] disabled:opacity-40"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} noValidate className="flex min-h-0 flex-1 flex-col">
          <div className="flex-1 space-y-4 overflow-y-auto overflow-x-hidden p-4">
          {missingRequired && (
            <div role="alert" className="studio-badge-warn flex flex-col gap-2 rounded-[4px] p-3 text-[13px] break-words [overflow-wrap:anywhere]">
              <div className="flex items-start gap-2">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                <div>
                  <p className="font-medium">
                    {t('modal.missingRequiredTitle', { label: requiredLabel })}
                  </p>
                  <p className="mt-0.5 opacity-90">
                    {t('modal.missingRequiredBody', { label: requiredLabel })}
                  </p>
                </div>
              </div>
              {onRefreshHealth && (
                <div>
                  <button
                    type="button"
                    onClick={onRefreshHealth}
                    className="inline-flex h-7 items-center gap-1.5 rounded-[4px] border border-[var(--warn-border)] bg-[var(--bg-canvas)] px-2.5 text-[12px] font-medium text-[var(--text-primary)] hover:bg-[var(--bg-hover)]"
                  >
                    <RefreshCw className="h-3.5 w-3.5" />
                    {t('modal.recheckEngines')}
                  </button>
                </div>
              )}
            </div>
          )}

          {!missingRequired && missingOptionalOffice && (
            <div className="flex items-start gap-2 rounded-[4px] border border-[var(--border)] bg-[var(--bg-panel)] p-3 text-[13px] text-[var(--text-secondary)] break-words [overflow-wrap:anywhere]">
              <Info className="mt-0.5 h-4 w-4 shrink-0" />
              <p>{t('modal.missingOptionalOfficeNote')}</p>
            </div>
          )}

          {!missingRequired && missingOptional && (
            <div className="flex items-start gap-2 rounded-[4px] border border-[var(--border)] bg-[var(--bg-panel)] p-3 text-[13px] text-[var(--text-secondary)] break-words [overflow-wrap:anywhere]">
              <Info className="mt-0.5 h-4 w-4 shrink-0" />
              <p>{t('modal.missingOptionalNote', { label: optionalLabel })}</p>
            </div>
          )}

          <FileDropzone
            accept={tool.accept}
            multiple={Boolean(tool.multiple)}
            files={files}
            disabled={missingRequired || submitting}
            onChange={handleFilesChange}
          />

          {inspecting && (
            <div className="flex items-center gap-2 rounded-[4px] border border-[var(--border)] bg-[var(--bg-panel)] px-3 py-2 text-[13px] text-[var(--text-secondary)]">
              <Loader2 className="h-3.5 w-3.5 animate-spin text-[var(--text-secondary)]" />
              <span>{t('modal.inspecting')}</span>
            </div>
          )}

          {!inspecting && inspectError && (
            <div className="studio-badge-warn flex items-center gap-2 rounded-[4px] px-3 py-2 text-[13px] break-words [overflow-wrap:anywhere]">
              <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
              <span className="min-w-0">{t('modal.inspectError')}</span>
            </div>
          )}

          {!inspecting && pdfInfo && (
            <div
              className={`flex flex-wrap items-center justify-between gap-2 rounded-[4px] px-3 py-2 text-[13px] break-words [overflow-wrap:anywhere] ${
                blockedByEncryption
                  ? 'studio-badge-warn'
                  : 'border border-[var(--border)] bg-[var(--bg-panel)] text-[var(--text-secondary)]'
              }`}
            >
              <div className="flex min-w-0 flex-wrap items-center gap-2">
                {pdfInfo.encrypted ? (
                  <Lock className="h-3.5 w-3.5 shrink-0" />
                ) : (
                  <FileText className="h-3.5 w-3.5 shrink-0 text-[var(--text-secondary)]" />
                )}
                <span className="font-medium text-[var(--text-primary)]">
                  {pdfInfo.encrypted
                    ? tool.id === 'unlock-pdf'
                      ? t('modal.encryptedUnlockReady')
                      : t('modal.encryptedBlocked')
                    : t('modal.pageCount', { count: pdfInfo.pages ?? '?' })}
                </span>
                <span className="text-[var(--text-muted)]">·</span>
                <span className="tabular-nums">{formatBytes(pdfInfo.size_bytes)}</span>
                {pdfInfo.title && (
                  <>
                    <span className="text-[var(--text-muted)]">·</span>
                    <span className="truncate text-[var(--text-muted)]">{pdfInfo.title}</span>
                  </>
                )}
              </div>

              {blockedByEncryption && onSwitchTool && (
                <button
                  type="button"
                  onClick={() => onSwitchTool('unlock-pdf', files)}
                  className="inline-flex h-7 shrink-0 items-center gap-1 rounded-[4px] border border-[var(--warn-border)] bg-[var(--bg-canvas)] px-2.5 text-[12px] font-medium text-[var(--text-primary)] hover:bg-[var(--bg-hover)]"
                >
                  <Unlock className="h-3.5 w-3.5" />
                  {t('modal.openInUnlock')}
                </button>
              )}
            </div>
          )}

          <ToolParamsForm
            params={tool.params}
            values={paramValues}
            fieldErrors={fieldErrors}
            dynamicOptions={dynamicOptions}
            disabled={missingRequired || submitting}
            onChange={updateParam}
          />

          {activePdfFile && tool.id === 'organize-pdf' && (
            <Suspense fallback={null}>
              <PdfThumbnailGrid
                file={activePdfFile}
                mode="organize"
                disabled={submitting}
                onPlanChange={(nextPlan) => {
                  setOrganizePlan(nextPlan)
                  setResult(null)
                  setError(null)
                }}
              />
            </Suspense>
          )}

          {activePdfFile &&
            (tool.id === 'delete-pages' ||
              tool.id === 'rotate-pdf' ||
              (tool.id === 'split-pdf' && paramValues.mode === 'ranges')) && (
              <Suspense fallback={null}>
                <PdfThumbnailGrid
                  file={activePdfFile}
                  mode="select"
                  variant={
                    tool.id === 'delete-pages'
                      ? 'delete'
                      : tool.id === 'rotate-pdf'
                        ? 'rotate'
                        : 'default'
                  }
                  selectedSpec={tool.id === 'split-pdf' ? paramValues.ranges : paramValues.pages}
                  rotateAngle={tool.id === 'rotate-pdf' ? Number(paramValues.angle || 0) : 0}
                  disabled={submitting}
                  onSelectionChange={(spec) =>
                    updateParam(tool.id === 'split-pdf' ? 'ranges' : 'pages', spec)
                  }
                />
              </Suspense>
            )}

          {activePdfFile && tool.id === 'redact-pdf' && (
            <Suspense fallback={null}>
              <VisualRedactCanvas
                file={activePdfFile}
                totalPages={pdfInfo?.pages || 1}
                areasJson={paramValues.areas}
                disabled={submitting}
                onAreasChange={(nextJson) => updateParam('areas', nextJson)}
              />
            </Suspense>
          )}

          {activePdfFile && tool.id === 'sign-pdf' && (
            <Suspense fallback={null}>
              <VisualSignCanvas
                file={activePdfFile}
                totalPages={pdfInfo?.pages || 1}
                value={signState}
                disabled={submitting}
                onChange={(next) => {
                  setSignState(next)
                  setResult(null)
                  setError(null)
                }}
              />
            </Suspense>
          )}

          {tool.id === 'compare-pdf' && files.length >= 2 && (
            <Suspense fallback={null}>
              <PdfCompareViewer fileA={files[0]} fileB={files[1]} />
            </Suspense>
          )}

          {activePdfFile && tool.id === 'annotate-pdf' && (
            <Suspense fallback={null}>
              <VisualAnnotateCanvas
                file={activePdfFile}
                totalPages={pdfInfo?.pages || 1}
                annotations={annotations}
                formValues={formValues}
                flattenForms={flattenForms}
                disabled={submitting}
                onAnnotationsChange={(next) => {
                  setAnnotations(next)
                  setResult(null)
                  setError(null)
                }}
                onFormValuesChange={setFormValues}
                onFlattenFormsChange={setFlattenForms}
              />
            </Suspense>
          )}

          {activePdfFile && tool.id === 'clean-metadata-pdf' && pdfInfo && (
            <div className="space-y-2 rounded-[4px] border border-[var(--border)] bg-[var(--bg-panel)] p-3 text-[13px]">
              <p className="font-medium text-[var(--text-primary)]">{t('modal.metadataPreviewTitle')}</p>
              {metaEntries.length === 0 && !pdfInfo.has_xmp ? (
                <p className="text-[12px]" style={{ color: 'var(--ok-text)' }}>
                  {t('modal.metadataClean')}
                </p>
              ) : (
                <div className="space-y-1">
                  {metaEntries.map(([key, val]) => (
                    <div
                      key={key}
                      className="flex items-start justify-between gap-3 rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] px-2.5 py-1.5 text-[12px]"
                    >
                      <span className="shrink-0 font-medium text-[var(--text-secondary)]">{key}</span>
                      <span className="truncate text-[var(--text-primary)]" title={val}>
                        {val}
                      </span>
                    </div>
                  ))}
                  {pdfInfo.has_xmp && (
                    <div className="studio-badge-warn rounded-[4px] px-2.5 py-1.5 text-[12px]">
                      {t('modal.metadataXmpPresent')}
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {(submitting || progress > 0) && (
            <div className="space-y-1.5" aria-live="polite">
              <div className="flex items-center justify-between text-[12px] tabular-nums text-[var(--text-secondary)]">
                <span>
                  {isProcessing
                    ? t('progress.processingElapsed', { seconds: elapsedSec })
                    : statusText}
                </span>
                {!isProcessing && <span>{progress}%</span>}
              </div>
              <div
                role="progressbar"
                aria-valuemin={0}
                aria-valuemax={100}
                aria-valuenow={isProcessing ? undefined : progress}
                className="h-1.5 overflow-hidden rounded-[4px] border border-[var(--border)] bg-[var(--bg-panel)]"
              >
                <div
                  className={`h-full bg-[var(--text-primary)] ${
                    isProcessing ? 'w-full animate-pulse opacity-80' : ''
                  }`}
                  style={isProcessing ? undefined : { width: `${progress}%` }}
                />
              </div>
            </div>
          )}

          {error && (
            <div role="alert" className="studio-badge-err rounded-[4px] p-3 text-[13px] break-words [overflow-wrap:anywhere]">
              {error}
            </div>
          )}

          {result && (
            <div
              role="status"
              aria-live="polite"
              className={`space-y-2 rounded-[4px] p-3 text-[13px] break-words [overflow-wrap:anywhere] ${
                isZeroRedact ? 'studio-badge-warn' : 'studio-badge-ok'
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <div className="min-w-0">
                  <div className="flex items-center gap-2 font-medium">
                    {isZeroRedact ? (
                      <AlertTriangle className="h-4 w-4 shrink-0" />
                    ) : (
                      <CheckCircle2 className="h-4 w-4 shrink-0" />
                    )}
                    <span className="truncate">
                      {isZeroRedact
                        ? t('modal.zeroRedactTitle', { filename: result.filename })
                        : result.filename}
                    </span>
                  </div>
                  {result.sizeSummary && (
                    <p className="mt-0.5 pl-6 text-[12px] opacity-90">
                      {t('modal.sizeLabel', { summary: result.sizeSummary })}
                    </p>
                  )}
                </div>
                <button
                  type="button"
                  disabled={saving}
                  onClick={() => saveResultBlob(result, true)}
                  className="inline-flex h-7 shrink-0 items-center gap-1 rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] px-2.5 text-[12px] font-medium text-[var(--text-primary)] hover:bg-[var(--bg-hover)] disabled:opacity-50"
                >
                  <Download className="h-3.5 w-3.5" />
                  {saving ? t('modal.saving') : t('modal.saveCopy')}
                </button>
              </div>
              {isZeroRedact && <p className="text-[12px] opacity-90">{t('modal.zeroRedactBody')}</p>}
              {result.savedPath && (
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="min-w-0 truncate text-[12px] opacity-90" title={result.savedPath}>
                    {t('modal.savedTo', { path: result.savedPath })}
                  </p>
                  <button
                    type="button"
                    onClick={handleRevealFolder}
                    className="inline-flex h-7 shrink-0 items-center gap-1 rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] px-2.5 text-[12px] font-medium text-[var(--text-primary)] hover:bg-[var(--bg-hover)]"
                  >
                    <FolderOpen className="h-3.5 w-3.5" />
                    {t('modal.showInFolder')}
                  </button>
                </div>
              )}
              {result.cancelled && (
                <p className="text-[12px]" style={{ color: 'var(--warn-text)' }}>
                  {t('modal.saveCancelled')}
                </p>
              )}
              {!isZeroRedact && result.count !== null && result.count !== undefined && (
                <p className="text-[12px] opacity-90">
                  {tool.id === 'clean-metadata-pdf'
                    ? t('modal.cleanedMetaCount', { count: result.count })
                    : tool.id === 'ocr-pdf'
                      ? t('modal.ocrWordCount', { count: result.count })
                      : tool.id === 'batch-process'
                        ? t('modal.batchProcessedCount', { count: result.count })
                        : tool.id === 'compare-pdf'
                          ? t('modal.compareChangedCount', { count: result.count })
                          : tool.id === 'annotate-pdf'
                            ? t('modal.annotateAppliedCount', { count: result.count })
                            : t('modal.redactedCount', { count: result.count })}
                </p>
              )}
              {result.notice && (
                <p className="text-[12px]" style={{ color: 'var(--warn-text)' }}>
                  {result.notice}
                </p>
              )}
              {result.blob && (chainSuggestions.length > 0 || onContinueWithFile) && (
                <div className="space-y-1.5 border-t border-[var(--border)] pt-2">
                  <p className="text-[12px] font-medium text-[var(--text-primary)]">
                    {t('modal.continueWithOutput')}
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {chainSuggestions.map((target) => (
                      <button
                        key={target.id}
                        type="button"
                        onClick={() => {
                          const outputFile = buildOutputFile()
                          if (outputFile && onSwitchTool) {
                            onSwitchTool(target.id, [outputFile])
                          }
                        }}
                        className="inline-flex h-7 items-center gap-1 rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] px-2.5 text-[12px] font-medium text-[var(--text-primary)] hover:bg-[var(--bg-hover)]"
                      >
                        <ArrowRight className="h-3 w-3" />
                        {target.title}
                      </button>
                    ))}
                    {onContinueWithFile && (
                      <button
                        type="button"
                        onClick={() => {
                          const outputFile = buildOutputFile()
                          if (outputFile) {
                            onContinueWithFile(outputFile)
                          }
                        }}
                        className="inline-flex h-7 items-center gap-1 rounded-[4px] border border-[var(--border)] bg-[var(--bg-panel)] px-2.5 text-[12px] font-medium text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]"
                      >
                        {t('modal.openInAllTools')}
                      </button>
                    )}
                  </div>
                </div>
              )}
            </div>
          )}
          </div>

          <div className="flex shrink-0 items-center justify-end gap-2 border-t border-[var(--border)] bg-[var(--bg-panel)] px-4 py-3">
            {submitting ? (
              <button
                type="button"
                onClick={handleCancelSubmit}
                className="h-8 rounded-[4px] border border-[var(--err-border)] bg-[var(--err-bg)] px-3 text-[14px] font-medium text-[var(--err-text)] hover:opacity-90"
              >
                {t('modal.cancel')}
              </button>
            ) : (
              <button
                type="button"
                disabled={saving}
                onClick={onClose}
                className="h-8 rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] px-3 text-[14px] font-medium text-[var(--text-primary)] hover:bg-[var(--bg-hover)] disabled:opacity-40"
              >
                {t('modal.close')}
              </button>
            )}
            <button
              type="submit"
              disabled={submitDisabled}
              className="inline-flex h-8 items-center gap-2 rounded-[4px] bg-[var(--accent)] px-4 text-[14px] font-medium text-[var(--accent-fg)] hover:bg-[var(--accent-hover)] disabled:cursor-not-allowed disabled:opacity-50"
            >
              {submitting && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
              {submitting ? t('modal.processing') : tool.actionLabel}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
