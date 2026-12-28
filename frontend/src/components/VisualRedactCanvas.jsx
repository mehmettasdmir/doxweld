import { ChevronLeft, ChevronRight, Loader2, Trash2, X } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { fetchPdfPagePreview } from '../api/client'
import { useI18n } from '../i18n/I18nContext'

function parseAreasList(raw) {
  try {
    const parsed = JSON.parse(raw || '[]')
    return Array.isArray(parsed) ? parsed : []
  } catch {
    return []
  }
}

export default function VisualRedactCanvas({
  file,
  totalPages = 1,
  areasJson = '',
  onAreasChange,
  disabled = false,
}) {
  const { t } = useI18n()
  const [pageNum, setPageNum] = useState(1)
  const [preview, setPreview] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [draft, setDraft] = useState(null)
  const containerRef = useRef(null)
  const startPointRef = useRef(null)
  const draftRef = useRef(null)

  useEffect(() => {
    setPageNum(1)
  }, [file])

  useEffect(() => {
    let active = true
    if (!file) {
      setPreview(null)
      return undefined
    }
    setLoading(true)
    setError('')
    fetchPdfPagePreview(file, pageNum, 860)
      .then((data) => {
        if (active) setPreview(data)
      })
      .catch((err) => {
        if (active) setError(err.message || t('visual.previewFailed'))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [file, pageNum])

  const boxes = parseAreasList(areasJson)
  const pageCount = preview?.total_pages || totalPages || 1
  const currentBoxes = boxes
    .map((box, index) => ({ box, index }))
    .filter(({ box }) => box.page === pageNum || box.page === 0)

  function getNormalizedPoint(event) {
    const rect = containerRef.current?.getBoundingClientRect()
    if (!rect || rect.width <= 0 || rect.height <= 0) return null
    const x = Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width))
    const y = Math.max(0, Math.min(1, (event.clientY - rect.top) / rect.height))
    return { x, y }
  }

  function handlePointerDown(event) {
    if (disabled || !preview) return
    if (event.target.closest('button')) return
    const pt = getNormalizedPoint(event)
    if (!pt) return
    startPointRef.current = pt
    const initial = { x0: pt.x, y0: pt.y, x1: pt.x, y1: pt.y }
    draftRef.current = initial
    setDraft(initial)
    event.currentTarget.setPointerCapture?.(event.pointerId)
  }

  function handlePointerMove(event) {
    if (!startPointRef.current) return
    const pt = getNormalizedPoint(event)
    if (!pt) return
    const start = startPointRef.current
    const nextDraft = {
      x0: Math.min(start.x, pt.x),
      y0: Math.min(start.y, pt.y),
      x1: Math.max(start.x, pt.x),
      y1: Math.max(start.y, pt.y),
    }
    draftRef.current = nextDraft
    setDraft(nextDraft)
  }

  function handlePointerUp() {
    if (!startPointRef.current) return
    startPointRef.current = null
    const current = draftRef.current
    draftRef.current = null
    setDraft(null)
    if (!current) return
    if (current.x1 - current.x0 < 0.01 || current.y1 - current.y0 < 0.01) return
    const nextBox = {
      page: pageNum,
      x0: Number(current.x0.toFixed(4)),
      y0: Number(current.y0.toFixed(4)),
      x1: Number(current.x1.toFixed(4)),
      y1: Number(current.y1.toFixed(4)),
    }
    const next = [...boxes, nextBox]
    onAreasChange?.(JSON.stringify(next))
  }

  function removeBox(index) {
    const next = boxes.filter((_, idx) => idx !== index)
    onAreasChange?.(next.length > 0 ? JSON.stringify(next) : '')
  }

  function clearPageBoxes() {
    const next = boxes.filter((box) => box.page !== pageNum)
    onAreasChange?.(next.length > 0 ? JSON.stringify(next) : '')
  }

  return (
    <div className="space-y-3 rounded-[4px] border border-[var(--border)] bg-[var(--bg-panel)] p-3">
      <div className="flex flex-wrap items-center justify-between gap-2 text-[12px]">
        <span className="font-medium text-[var(--text-primary)]">
          {t('visual.redactHint', { count: boxes.length })}
        </span>
        <div className="flex items-center gap-1.5">
          {currentBoxes.length > 0 && (
            <button
              type="button"
              disabled={disabled}
              onClick={clearPageBoxes}
              className="inline-flex items-center gap-1 rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] px-2 py-1 text-[12px] text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]"
            >
              <Trash2 className="h-3 w-3" />
              {t('visual.clearPage')}
            </button>
          )}
          {boxes.length > 0 && (
            <button
              type="button"
              disabled={disabled}
              onClick={() => onAreasChange?.('')}
              className="studio-badge-err rounded-[4px] px-2 py-1 text-[12px] font-medium hover:opacity-85"
            >
              {t('visual.clearAllBoxes')}
            </button>
          )}
          <div className="flex items-center gap-1 rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] px-1 py-0.5">
            <button
              type="button"
              disabled={pageNum <= 1 || loading}
              onClick={() => setPageNum((p) => Math.max(1, p - 1))}
              aria-label={t('visual.prevPage')}
              className="rounded-[4px] p-1 text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] disabled:opacity-35"
            >
              <ChevronLeft className="h-3.5 w-3.5" />
            </button>
            <span className="min-w-10 text-center tabular-nums text-[var(--text-primary)]">
              {pageNum} / {pageCount}
            </span>
            <button
              type="button"
              disabled={pageNum >= pageCount || loading}
              onClick={() => setPageNum((p) => Math.min(pageCount, p + 1))}
              aria-label={t('visual.nextPage')}
              className="rounded-[4px] p-1 text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] disabled:opacity-35"
            >
              <ChevronRight className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      </div>

      {loading && !preview && (
        <div className="flex items-center justify-center gap-2 py-8 text-[13px] text-[var(--text-secondary)]">
          <Loader2 className="h-4 w-4 animate-spin text-[var(--text-secondary)]" />
          <span>{t('visual.loadingPage')}</span>
        </div>
      )}

      {error && <div className="studio-badge-warn rounded-[4px] px-3 py-2 text-[13px]">{error}</div>}

      {preview && (
        <div className="flex justify-center overflow-auto rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] p-2">
          <div
            ref={containerRef}
            onPointerDown={handlePointerDown}
            onPointerMove={handlePointerMove}
            onPointerUp={handlePointerUp}
            onPointerCancel={handlePointerUp}
            className="relative max-w-full cursor-crosshair select-none touch-none"
          >
            <img
              src={preview.data_url}
              alt={t('visual.pageLabel', { page: pageNum })}
              draggable={false}
              className="block max-h-[380px] w-auto border border-[var(--border)]"
            />
            {currentBoxes.map(({ box, index }) => {
              const isRatio =
                Math.max(Math.abs(box.x0), Math.abs(box.y0), Math.abs(box.x1), Math.abs(box.y1)) <= 1.0
              if (!isRatio) return null
              return (
                <div
                  key={index}
                  className="absolute border border-red-400 bg-black/85"
                  style={{
                    left: `${box.x0 * 100}%`,
                    top: `${box.y0 * 100}%`,
                    width: `${(box.x1 - box.x0) * 100}%`,
                    height: `${(box.y1 - box.y0) * 100}%`,
                  }}
                >
                  <button
                    type="button"
                    onClick={() => removeBox(index)}
                    aria-label={t('visual.removeBox')}
                    className="absolute -top-2 -right-2 flex h-4 w-4 items-center justify-center rounded-[4px] bg-red-600 text-white hover:bg-red-500"
                  >
                    <X className="h-2.5 w-2.5" />
                  </button>
                </div>
              )
            })}
            {draft && (
              <div
                className="pointer-events-none absolute border border-dashed bg-black/65"
                style={{
                  borderColor: 'var(--accent)',
                  left: `${draft.x0 * 100}%`,
                  top: `${draft.y0 * 100}%`,
                  width: `${(draft.x1 - draft.x0) * 100}%`,
                  height: `${(draft.y1 - draft.y0) * 100}%`,
                }}
              />
            )}
          </div>
        </div>
      )}
    </div>
  )
}
