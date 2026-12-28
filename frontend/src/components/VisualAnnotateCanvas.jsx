import { ChevronLeft, ChevronRight, Highlighter, Loader2, Square, Trash2, Type } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { fetchPdfFormFields, fetchPdfPagePreview } from '../api/client'
import { useI18n } from '../i18n/I18nContext'

export default function VisualAnnotateCanvas({
  file,
  totalPages = 1,
  annotations,
  formValues,
  flattenForms,
  onAnnotationsChange,
  onFormValuesChange,
  onFlattenFormsChange,
  disabled = false,
}) {
  const { t } = useI18n()
  const [pageState, setPageState] = useState({ file, page: 1 })
  const pageNum = pageState.file === file ? pageState.page : 1
  const setPageNum = (updater) => {
    setPageState((prev) => {
      const current = prev.file === file ? prev.page : 1
      const next = typeof updater === 'function' ? updater(current) : updater
      return { file, page: Math.max(1, Math.min(totalPages, next)) }
    })
  }
  const [mode, setMode] = useState('text')
  const [textInput, setTextInput] = useState('')
  const [fontSize, setFontSize] = useState(14)
  const [color, setColor] = useState('#1f5fbf')
  const [preview, setPreview] = useState(null)
  const [loadingPage, setLoadingPage] = useState(false)
  const [pageError, setPageError] = useState('')
  const [formFields, setFormFields] = useState([])
  const [loadingForms, setLoadingForms] = useState(false)
  const [draft, setDraft] = useState(null)
  const draftRef = useRef(null)
  const boxRef = useRef(null)

  useEffect(() => {
    let active = true
    if (!file) {
      setPreview(null)
      return undefined
    }
    const controller = new AbortController()
    setLoadingPage(true)
    setPageError('')
    fetchPdfPagePreview(file, pageNum, 820, controller.signal)
      .then((res) => {
        if (active) setPreview(res)
      })
      .catch((err) => {
        if (!active || err?.name === 'AbortError') return
        setPageError(err.message || t('visual.previewFailed'))
      })
      .finally(() => {
        if (active) setLoadingPage(false)
      })
    return () => {
      active = false
      controller.abort()
    }
  }, [file, pageNum])

  useEffect(() => {
    let active = true
    if (!file) {
      setFormFields([])
      return undefined
    }
    const controller = new AbortController()
    setLoadingForms(true)
    fetchPdfFormFields(file, controller.signal)
      .then((res) => {
        if (!active) return
        const fields = Array.isArray(res?.fields) ? res.fields : []
        setFormFields(fields)
        const defaults = {}
        for (const field of fields) {
          defaults[field.name] = field.value
        }
        onFormValuesChange(defaults)
      })
      .catch((err) => {
        if (!active || err?.name === 'AbortError') return
        setFormFields([])
      })
      .finally(() => {
        if (active) setLoadingForms(false)
      })
    return () => {
      active = false
      controller.abort()
    }
  }, [file])

  function getNormPoint(event) {
    const rect = boxRef.current?.getBoundingClientRect()
    if (!rect || rect.width <= 0 || rect.height <= 0) return null
    return {
      x: Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width)),
      y: Math.max(0, Math.min(1, (event.clientY - rect.top) / rect.height)),
    }
  }

  function handlePointerDown(event) {
    if (disabled) return
    const pt = getNormPoint(event)
    if (!pt) return
    if (mode === 'text') {
      const value = textInput.trim()
      if (!value) return
      const next = [
        ...annotations,
        {
          id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
          type: 'text',
          page: pageNum,
          x: pt.x,
          y: pt.y,
          text: value,
          font_size: Math.max(8, Math.min(Number(fontSize) || 14, 72)),
          color,
        },
      ]
      onAnnotationsChange(next)
      return
    }
    const nextDraft = { x0: pt.x, y0: pt.y, x1: pt.x, y1: pt.y }
    draftRef.current = nextDraft
    setDraft(nextDraft)
    event.currentTarget.setPointerCapture?.(event.pointerId)
  }

  function handlePointerMove(event) {
    if (!draftRef.current) return
    const pt = getNormPoint(event)
    if (!pt) return
    const nextDraft = { ...draftRef.current, x1: pt.x, y1: pt.y }
    draftRef.current = nextDraft
    setDraft(nextDraft)
  }

  function handlePointerUp() {
    const finalDraft = draftRef.current
    draftRef.current = null
    setDraft(null)
    if (!finalDraft || mode === 'text') return
    const x0 = Math.min(finalDraft.x0, finalDraft.x1)
    const y0 = Math.min(finalDraft.y0, finalDraft.y1)
    const x1 = Math.max(finalDraft.x0, finalDraft.x1)
    const y1 = Math.max(finalDraft.y0, finalDraft.y1)
    if (x1 - x0 < 0.01 || y1 - y0 < 0.01) return
    onAnnotationsChange([
      ...annotations,
      {
        id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
        type: mode,
        page: pageNum,
        x0,
        y0,
        x1,
        y1,
        color: mode === 'highlight' ? (color === '#1f5fbf' ? '#facc15' : color) : color,
        stroke_width: 2,
      },
    ])
  }

  function handlePointerCancel() {
    draftRef.current = null
    setDraft(null)
  }

  function switchMode(nextMode) {
    setMode(nextMode)
    if (nextMode === 'highlight' && color === '#1f5fbf') {
      setColor('#facc15')
    } else if (nextMode !== 'highlight' && color === '#facc15') {
      setColor('#1f5fbf')
    }
  }

  const pageItems = annotations.filter((item) => item.page === pageNum)

  return (
    <div className="space-y-3 rounded-[4px] border border-[var(--border)] bg-[var(--bg-panel)] p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="inline-flex overflow-hidden rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)]">
          <button
            type="button"
            disabled={disabled}
            onClick={() => switchMode('text')}
            className={`inline-flex h-7 items-center gap-1 px-2.5 text-[12px] font-medium ${
              mode === 'text'
                ? 'bg-[var(--accent)] text-[var(--accent-fg)]'
                : 'text-[var(--text-secondary)] hover:bg-[var(--bg-hover)]'
            }`}
          >
            <Type className="h-3.5 w-3.5" />
            {t('annotate.modeText')}
          </button>
          <button
            type="button"
            disabled={disabled}
            onClick={() => switchMode('highlight')}
            className={`inline-flex h-7 items-center gap-1 border-l border-[var(--border)] px-2.5 text-[12px] font-medium ${
              mode === 'highlight'
                ? 'bg-[var(--accent)] text-[var(--accent-fg)]'
                : 'text-[var(--text-secondary)] hover:bg-[var(--bg-hover)]'
            }`}
          >
            <Highlighter className="h-3.5 w-3.5" />
            {t('annotate.modeHighlight')}
          </button>
          <button
            type="button"
            disabled={disabled}
            onClick={() => switchMode('rect')}
            className={`inline-flex h-7 items-center gap-1 border-l border-[var(--border)] px-2.5 text-[12px] font-medium ${
              mode === 'rect'
                ? 'bg-[var(--accent)] text-[var(--accent-fg)]'
                : 'text-[var(--text-secondary)] hover:bg-[var(--bg-hover)]'
            }`}
          >
            <Square className="h-3.5 w-3.5" />
            {t('annotate.modeRect')}
          </button>
        </div>

        <div className="flex items-center gap-1.5">
          <button
            type="button"
            disabled={pageNum <= 1 || disabled}
            onClick={() => setPageNum((p) => Math.max(1, p - 1))}
            aria-label={t('visual.prevPage')}
            className="flex h-7 w-7 items-center justify-center rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] disabled:opacity-40"
          >
            <ChevronLeft className="h-4 w-4" />
          </button>
          <span className="min-w-[56px] text-center text-[12px] font-medium tabular-nums text-[var(--text-primary)]">
            {pageNum} / {totalPages}
          </span>
          <button
            type="button"
            disabled={pageNum >= totalPages || disabled}
            onClick={() => setPageNum((p) => Math.min(totalPages, p + 1))}
            aria-label={t('visual.nextPage')}
            className="flex h-7 w-7 items-center justify-center rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] disabled:opacity-40"
          >
            <ChevronRight className="h-4 w-4" />
          </button>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        {mode === 'text' && (
          <input
            type="text"
            value={textInput}
            disabled={disabled}
            onChange={(e) => setTextInput(e.target.value)}
            placeholder={t('annotate.textPlaceholder')}
            className="studio-input h-8 min-w-[180px] flex-1 rounded-[4px] px-2.5 text-[13px]"
          />
        )}
        {mode === 'text' && (
          <label className="flex items-center gap-1.5 text-[12px] text-[var(--text-secondary)]">
            <span>{t('annotate.fontSize')}</span>
            <input
              type="number"
              min={8}
              max={72}
              value={fontSize}
              disabled={disabled}
              onChange={(e) => setFontSize(Number(e.target.value))}
              className="studio-input h-8 w-16 rounded-[4px] px-2 text-[13px]"
            />
          </label>
        )}
        <label className="flex items-center gap-1.5 text-[12px] text-[var(--text-secondary)]">
          <span>{t('annotate.color')}</span>
          <input
            type="color"
            value={color}
            disabled={disabled}
            onChange={(e) => setColor(e.target.value)}
            className="h-8 w-10 cursor-pointer rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] p-0.5"
          />
        </label>
        <span className="text-[12px] text-[var(--text-muted)]">
          {mode === 'text' ? t('annotate.hintText') : t('annotate.hintDraw')}
        </span>
      </div>

      {pageError && (
        <div role="alert" className="studio-badge-err rounded-[4px] px-3 py-2 text-[12px]">
          {pageError}
        </div>
      )}

      <div className="flex justify-center overflow-hidden rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] p-2">
        {loadingPage || !preview ? (
          <div className="flex h-64 items-center gap-2 text-[13px] text-[var(--text-secondary)]">
            <Loader2 className="h-4 w-4 animate-spin" />
            <span>{t('visual.loadingPage')}</span>
          </div>
        ) : (
          <div
            ref={boxRef}
            onPointerDown={handlePointerDown}
            onPointerMove={handlePointerMove}
            onPointerUp={handlePointerUp}
            onPointerCancel={handlePointerCancel}
            className="relative inline-block max-w-full select-none touch-none border border-[var(--border)] bg-[#ffffff]"
            style={{ cursor: mode === 'text' ? 'text' : 'crosshair' }}
          >
            <img src={preview.data_url} alt="" draggable={false} className="block max-h-[420px] w-auto max-w-full" />

            {pageItems.map((item) =>
              item.type === 'text' ? (
                <div
                  key={item.id}
                  className="pointer-events-none absolute whitespace-nowrap font-medium leading-none"
                  style={{
                    left: `${item.x * 100}%`,
                    top: `${item.y * 100}%`,
                    color: item.color,
                    fontSize: `${Math.max(10, Math.round(item.font_size * 0.72))}px`,
                  }}
                >
                  {item.text}
                </div>
              ) : (
                <div
                  key={item.id}
                  className="pointer-events-none absolute"
                  style={{
                    left: `${item.x0 * 100}%`,
                    top: `${item.y0 * 100}%`,
                    width: `${(item.x1 - item.x0) * 100}%`,
                    height: `${(item.y1 - item.y0) * 100}%`,
                    backgroundColor: item.type === 'highlight' ? item.color : 'transparent',
                    opacity: item.type === 'highlight' ? 0.35 : 1,
                    border: item.type === 'rect' ? `2px solid ${item.color}` : 'none',
                  }}
                />
              ),
            )}

            {draft && mode !== 'text' && (
              <div
                className="pointer-events-none absolute"
                style={{
                  left: `${Math.min(draft.x0, draft.x1) * 100}%`,
                  top: `${Math.min(draft.y0, draft.y1) * 100}%`,
                  width: `${Math.abs(draft.x1 - draft.x0) * 100}%`,
                  height: `${Math.abs(draft.y1 - draft.y0) * 100}%`,
                  backgroundColor: mode === 'highlight' ? color : 'transparent',
                  opacity: mode === 'highlight' ? 0.35 : 1,
                  border: mode === 'rect' ? `2px dashed ${color}` : 'none',
                }}
              />
            )}
          </div>
        )}
      </div>

      {annotations.length > 0 && (
        <div className="space-y-1.5 rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] p-2.5">
          <div className="flex items-center justify-between text-[12px]">
            <span className="font-medium text-[var(--text-primary)]">
              {t('annotate.itemsTitle', { count: annotations.length })}
            </span>
            <button
              type="button"
              disabled={disabled}
              onClick={() => onAnnotationsChange(annotations.filter((item) => item.page !== pageNum))}
              className="text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
            >
              {t('annotate.clearPage')}
            </button>
          </div>
          <div className="max-h-28 space-y-1 overflow-y-auto">
            {annotations.map((item) => (
              <div key={item.id} className="flex items-center justify-between gap-2 text-[12px] text-[var(--text-secondary)]">
                <span className="truncate">
                  {t('annotate.pageShort', { page: item.page })} ·{' '}
                  {item.type === 'text'
                    ? `${t('annotate.typeText')}: ${item.text}`
                    : item.type === 'highlight'
                      ? t('annotate.typeHighlight')
                      : t('annotate.typeRect')}
                </span>
                <button
                  type="button"
                  disabled={disabled}
                  onClick={() => onAnnotationsChange(annotations.filter((entry) => entry.id !== item.id))}
                  aria-label={t('annotate.removeItem')}
                  className="flex h-6 w-6 shrink-0 items-center justify-center rounded-[4px] hover:bg-[var(--bg-hover)] hover:text-[var(--err-text)]"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="space-y-2 rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] p-2.5">
        <div className="flex items-center justify-between text-[12px]">
          <span className="font-medium text-[var(--text-primary)]">
            {t('annotate.formsTitle', { count: formFields.length })}
          </span>
          {loadingForms && <Loader2 className="h-3.5 w-3.5 animate-spin text-[var(--text-muted)]" />}
        </div>

        {formFields.length === 0 ? (
          <p className="text-[12px] text-[var(--text-muted)]">{t('annotate.noForms')}</p>
        ) : (
          <div className="space-y-2">
            {formFields.map((field) => (
              <div key={field.name} className="space-y-1 text-[12px]">
                {field.field_type === 'checkbox' ? (
                  <label className="flex cursor-pointer items-center gap-2 text-[var(--text-primary)]">
                    <input
                      type="checkbox"
                      disabled={disabled}
                      checked={Boolean(formValues[field.name])}
                      onChange={(e) =>
                        onFormValuesChange({ ...formValues, [field.name]: e.target.checked })
                      }
                      className="h-4 w-4"
                      style={{ accentColor: 'var(--accent)' }}
                    />
                    <span>
                      {field.label} ({t('annotate.pageShort', { page: field.page })})
                    </span>
                  </label>
                ) : field.field_type === 'choice' ? (
                  <label className="block space-y-1">
                    <span className="text-[var(--text-secondary)]">
                      {field.label} ({t('annotate.pageShort', { page: field.page })})
                    </span>
                    <select
                      disabled={disabled}
                      value={String(formValues[field.name] ?? '')}
                      onChange={(e) =>
                        onFormValuesChange({ ...formValues, [field.name]: e.target.value })
                      }
                      className="studio-input h-8 w-full rounded-[4px] px-2 text-[13px]"
                    >
                      {!field.options.includes(String(formValues[field.name] ?? '')) && (
                        <option value={String(formValues[field.name] ?? '')}>
                          {String(formValues[field.name] ?? '') || '—'}
                        </option>
                      )}
                      {field.options.map((opt) => (
                        <option key={opt} value={opt}>
                          {opt}
                        </option>
                      ))}
                    </select>
                  </label>
                ) : (
                  <label className="block space-y-1">
                    <span className="text-[var(--text-secondary)]">
                      {field.label} ({t('annotate.pageShort', { page: field.page })})
                    </span>
                    <input
                      type="text"
                      disabled={disabled}
                      value={String(formValues[field.name] ?? '')}
                      onChange={(e) =>
                        onFormValuesChange({ ...formValues, [field.name]: e.target.value })
                      }
                      className="studio-input h-8 w-full rounded-[4px] px-2 text-[13px]"
                    />
                  </label>
                )}
              </div>
            ))}

            <label className="flex cursor-pointer items-center gap-2 border-t border-[var(--border)] pt-2 text-[12px] text-[var(--text-primary)]">
              <input
                type="checkbox"
                disabled={disabled}
                checked={Boolean(flattenForms)}
                onChange={(e) => onFlattenFormsChange(e.target.checked)}
                className="h-4 w-4"
                style={{ accentColor: 'var(--accent)' }}
              />
              <span>{t('annotate.flattenForms')}</span>
            </label>
          </div>
        )}
      </div>
    </div>
  )
}
