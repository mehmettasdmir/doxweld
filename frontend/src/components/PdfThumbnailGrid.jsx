import {
  ArrowLeft,
  ArrowRight,
  Check,
  Loader2,
  RotateCcw,
  RotateCw,
  Trash2,
} from 'lucide-react'
import { useEffect, useMemo, useRef, useState } from 'react'
import { fetchPdfThumbnails } from '../api/client'
import { useI18n } from '../i18n/I18nContext'

function formatPageRanges(numbers) {
  const sorted = Array.from(new Set(numbers)).sort((a, b) => a - b)
  if (sorted.length === 0) return ''
  const parts = []
  let start = sorted[0]
  let end = sorted[0]
  for (let i = 1; i < sorted.length; i += 1) {
    if (sorted[i] === end + 1) {
      end = sorted[i]
    } else {
      parts.push(start === end ? `${start}` : `${start}-${end}`)
      start = sorted[i]
      end = sorted[i]
    }
  }
  parts.push(start === end ? `${start}` : `${start}-${end}`)
  return parts.join(', ')
}

function parseSelectionSpec(spec, totalPages) {
  const raw = String(spec || '').trim().toLowerCase()
  if (!raw || !totalPages) return new Set()
  if (raw === 'all') {
    return new Set(Array.from({ length: totalPages }, (_, i) => i + 1))
  }
  const result = new Set()
  for (const part of raw.split(',')) {
    const token = part.trim()
    if (!token) continue
    if (token.includes('-')) {
      const [a, b] = token.split('-').map((v) => v.trim())
      if (/^\d+$/.test(a) && /^\d+$/.test(b)) {
        const s = Number(a)
        const e = Number(b)
        if (s >= 1 && e >= s) {
          for (let n = s; n <= Math.min(e, totalPages); n += 1) {
            result.add(n)
          }
        }
      }
    } else if (/^\d+$/.test(token)) {
      const n = Number(token)
      if (n >= 1 && n <= totalPages) result.add(n)
    }
  }
  return result
}

export default function PdfThumbnailGrid({
  file,
  mode = 'select',
  variant = 'default',
  selectedSpec = '',
  rotateAngle = 0,
  onSelectionChange,
  onPlanChange,
  disabled = false,
}) {
  const { t } = useI18n()
  const [thumbs, setThumbs] = useState([])
  const [totalPages, setTotalPages] = useState(0)
  const [loading, setLoading] = useState(false)
  const [loadingMore, setLoadingMore] = useState(false)
  const [error, setError] = useState('')
  const [plan, setPlan] = useState([])
  const [dragIndex, setDragIndex] = useState(null)
  const loadGenRef = useRef(0)

  useEffect(() => {
    let active = true
    loadGenRef.current += 1
    setThumbs([])
    setTotalPages(0)
    setError('')
    setPlan([])
    if (!file) return undefined

    setLoading(true)
    fetchPdfThumbnails(file, 1, 36, 180)
      .then((data) => {
        if (!active) return
        const items = Array.isArray(data?.items) ? data.items : []
        const total = Number(data?.total_pages || items.length)
        setThumbs(items)
        setTotalPages(total)
        if (mode === 'organize') {
          const initialPlan = Array.from({ length: total }, (_, idx) => ({
            page: idx + 1,
            rotate: 0,
            removed: false,
          }))
          setPlan(initialPlan)
          onPlanChange?.(initialPlan.map(({ page, rotate }) => ({ page, rotate })))
        }
      })
      .catch((err) => {
        if (!active) return
        setError(err.message || t('visual.previewFailed'))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [file, mode])

  async function handleLoadMore() {
    if (!file || loadingMore || thumbs.length >= totalPages) return
    const gen = loadGenRef.current
    setLoadingMore(true)
    try {
      const next = await fetchPdfThumbnails(file, thumbs.length + 1, 36, 180)
      if (gen !== loadGenRef.current) return
      const more = Array.isArray(next?.items) ? next.items : []
      setThumbs((prev) => [...prev, ...more])
    } catch (err) {
      if (gen !== loadGenRef.current) return
      setError(err.message || t('visual.previewFailed'))
    } finally {
      if (gen === loadGenRef.current) setLoadingMore(false)
    }
  }

  function emitPlan(nextPlan) {
    setPlan(nextPlan)
    const activeEntries = nextPlan
      .filter((item) => !item.removed)
      .map(({ page, rotate }) => ({ page, rotate }))
    onPlanChange?.(activeEntries)
  }

  function toggleSelectPage(pageNum) {
    if (disabled) return
    const next = parseSelectionSpec(selectedSpec, totalPages)
    if (next.has(pageNum)) {
      next.delete(pageNum)
    } else {
      next.add(pageNum)
    }
    const spec = formatPageRanges(next)
    onSelectionChange?.(spec)
  }

  function handleSelectAll() {
    if (disabled || totalPages === 0) return
    if (variant === 'rotate') {
      onSelectionChange?.('all')
    } else {
      onSelectionChange?.(formatPageRanges(Array.from({ length: totalPages }, (_, i) => i + 1)))
    }
  }

  function handleMove(index, delta) {
    if (disabled) return
    const target = index + delta
    if (target < 0 || target >= plan.length) return
    const next = [...plan]
    const [moved] = next.splice(index, 1)
    next.splice(target, 0, moved)
    emitPlan(next)
  }

  function handleDropItem(targetIndex) {
    if (disabled || dragIndex === null || dragIndex === targetIndex) {
      setDragIndex(null)
      return
    }
    const next = [...plan]
    const [moved] = next.splice(dragIndex, 1)
    next.splice(targetIndex, 0, moved)
    setDragIndex(null)
    emitPlan(next)
  }

  function handleRotateItem(index) {
    if (disabled) return
    const next = plan.map((item, idx) =>
      idx === index ? { ...item, rotate: (item.rotate + 90) % 360 } : item,
    )
    emitPlan(next)
  }

  function handleToggleRemove(index) {
    if (disabled) return
    const next = plan.map((item, idx) =>
      idx === index ? { ...item, removed: !item.removed } : item,
    )
    emitPlan(next)
  }

  function handleResetPlan() {
    if (disabled) return
    const reset = Array.from({ length: totalPages }, (_, idx) => ({
      page: idx + 1,
      rotate: 0,
      removed: false,
    }))
    emitPlan(reset)
  }

  const thumbMap = useMemo(() => new Map(thumbs.map((item) => [item.page, item])), [thumbs])
  const selectedSet = useMemo(
    () => (mode === 'select' ? parseSelectionSpec(selectedSpec, totalPages) : new Set()),
    [mode, selectedSpec, totalPages],
  )

  if (loading) {
    return (
      <div className="flex items-center gap-2 rounded-[4px] border border-[var(--border)] bg-[var(--bg-panel)] px-3 py-4 text-[13px] text-[var(--text-secondary)]">
        <Loader2 className="h-4 w-4 animate-spin text-[var(--text-secondary)]" />
        <span>{t('visual.loadingThumbnails')}</span>
      </div>
    )
  }

  if (error) {
    return <div className="studio-badge-warn rounded-[4px] px-3 py-2 text-[13px]">{error}</div>
  }

  if (thumbs.length === 0) return null

  const activeCount = mode === 'organize' ? plan.filter((item) => !item.removed).length : selectedSet.size

  return (
    <div className="space-y-3 rounded-[4px] border border-[var(--border)] bg-[var(--bg-panel)] p-3">
      <div className="flex flex-wrap items-center justify-between gap-2 text-[12px]">
        <span className="font-medium text-[var(--text-primary)]">
          {mode === 'organize'
            ? t('visual.organizeHeader', { active: activeCount, total: totalPages })
            : t('visual.selectHeader', { count: activeCount, total: totalPages })}
        </span>
        <div className="flex items-center gap-1.5">
          {mode === 'select' ? (
            <>
              <button
                type="button"
                disabled={disabled}
                onClick={handleSelectAll}
                className="rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] px-2.5 py-1 text-[12px] font-medium text-[var(--text-primary)] hover:bg-[var(--bg-hover)] disabled:opacity-40"
              >
                {t('visual.selectAll')}
              </button>
              <button
                type="button"
                disabled={disabled}
                onClick={() => onSelectionChange?.('')}
                className="rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] px-2.5 py-1 text-[12px] font-medium text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)] disabled:opacity-40"
              >
                {t('visual.clearSelection')}
              </button>
            </>
          ) : (
            <button
              type="button"
              disabled={disabled}
              onClick={handleResetPlan}
              className="inline-flex items-center gap-1 rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] px-2.5 py-1 text-[12px] font-medium text-[var(--text-primary)] hover:bg-[var(--bg-hover)] disabled:opacity-40"
            >
              <RotateCcw className="h-3 w-3" />
              {t('visual.resetOrder')}
            </button>
          )}
        </div>
      </div>

      <div className="grid max-h-[310px] grid-cols-3 gap-2 overflow-y-auto pr-1 sm:grid-cols-4 md:grid-cols-5">
        {mode === 'select'
          ? thumbs.map((item) => {
              const selected = selectedSet.has(item.page)
              const cardStyle = selected
                ? variant === 'delete'
                  ? { borderColor: 'var(--err-border)', backgroundColor: 'var(--err-bg)' }
                  : { borderColor: 'var(--accent)', backgroundColor: 'var(--accent-soft)' }
                : { borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)' }
              const previewRotation = selected && variant === 'rotate' ? Number(rotateAngle || 0) : 0
              return (
                <button
                  key={item.page}
                  type="button"
                  disabled={disabled}
                  onClick={() => toggleSelectPage(item.page)}
                  aria-pressed={selected}
                  className="relative flex flex-col items-center gap-1.5 rounded-[4px] border p-2 text-center hover:bg-[var(--bg-hover)]"
                  style={cardStyle}
                >
                  <div className="flex h-24 w-full items-center justify-center overflow-hidden rounded-[4px] border border-[var(--border)] bg-white p-0.5">
                    <img
                      src={item.data_url}
                      alt={t('visual.pageLabel', { page: item.page })}
                      className="max-h-full max-w-full object-contain"
                      style={{ transform: previewRotation ? `rotate(${previewRotation}deg)` : undefined }}
                    />
                  </div>
                  <span className="text-[12px] font-medium tabular-nums text-[var(--text-primary)]">
                    {t('visual.pageLabel', { page: item.page })}
                  </span>
                  {selected && (
                    <span
                      className="absolute top-1.5 right-1.5 flex h-5 w-5 items-center justify-center rounded-[4px]"
                      style={
                        variant === 'delete'
                          ? { backgroundColor: '#dc2626', color: '#ffffff' }
                          : { backgroundColor: 'var(--accent)', color: 'var(--accent-fg)' }
                      }
                    >
                      {variant === 'delete' ? <Trash2 className="h-3 w-3" /> : <Check className="h-3 w-3" />}
                    </span>
                  )}
                </button>
              )
            })
          : plan.map((entry, idx) => {
              const thumb = thumbMap.get(entry.page)
              const cardStyle = entry.removed
                ? { borderColor: 'var(--err-border)', backgroundColor: 'var(--err-bg)', opacity: 0.65 }
                : dragIndex === idx
                  ? { borderColor: 'var(--accent)', backgroundColor: 'var(--accent-soft)' }
                  : { borderColor: 'var(--border)', backgroundColor: 'var(--bg-canvas)' }
              return (
                <div
                  key={`${entry.page}-${idx}`}
                  draggable={!disabled}
                  onDragStart={() => setDragIndex(idx)}
                  onDragOver={(e) => {
                    e.preventDefault()
                  }}
                  onDrop={() => handleDropItem(idx)}
                  onDragEnd={() => setDragIndex(null)}
                  className={`relative flex flex-col items-center gap-1.5 rounded-[4px] border p-2 ${
                    entry.removed ? '' : 'cursor-grab'
                  }`}
                  style={cardStyle}
                >
                  <div className="flex h-24 w-full items-center justify-center overflow-hidden rounded-[4px] border border-[var(--border)] bg-white p-0.5">
                    {thumb ? (
                      <img
                        src={thumb.data_url}
                        alt={t('visual.pageLabel', { page: entry.page })}
                        className="max-h-full max-w-full object-contain"
                        style={{ transform: entry.rotate ? `rotate(${entry.rotate}deg)` : undefined }}
                      />
                    ) : (
                      <span className="text-[12px] font-medium text-zinc-700">#{entry.page}</span>
                    )}
                  </div>
                  <div className="flex w-full items-center justify-between text-[12px] text-[var(--text-secondary)]">
                    <span className="tabular-nums font-medium">{t('visual.pageLabel', { page: entry.page })}</span>
                    {entry.rotate > 0 && (
                      <span className="font-medium text-[var(--text-primary)]">
                        {entry.rotate}°
                      </span>
                    )}
                  </div>
                  <div className="flex w-full items-center justify-between gap-1">
                    <button
                      type="button"
                      disabled={disabled || idx === 0}
                      onClick={() => handleMove(idx, -1)}
                      aria-label={t('visual.moveLeft')}
                      className="flex h-6 flex-1 items-center justify-center rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] disabled:opacity-35"
                    >
                      <ArrowLeft className="h-3 w-3" />
                    </button>
                    <button
                      type="button"
                      disabled={disabled}
                      onClick={() => handleRotateItem(idx)}
                      aria-label={t('visual.rotate90')}
                      className="flex h-6 flex-1 items-center justify-center rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] text-[var(--text-secondary)] hover:bg-[var(--bg-hover)]"
                    >
                      <RotateCw className="h-3 w-3" />
                    </button>
                    <button
                      type="button"
                      disabled={disabled}
                      onClick={() => handleToggleRemove(idx)}
                      aria-label={entry.removed ? t('visual.restorePage') : t('visual.removePage')}
                      className={`flex h-6 flex-1 items-center justify-center rounded-[4px] border ${
                        entry.removed
                          ? 'studio-badge-ok'
                          : 'border-[var(--border)] bg-[var(--bg-canvas)] hover:bg-[var(--err-bg)]'
                      }`}
                      style={entry.removed ? undefined : { color: 'var(--err-text)' }}
                    >
                      {entry.removed ? <RotateCcw className="h-3 w-3" /> : <Trash2 className="h-3 w-3" />}
                    </button>
                    <button
                      type="button"
                      disabled={disabled || idx === plan.length - 1}
                      onClick={() => handleMove(idx, 1)}
                      aria-label={t('visual.moveRight')}
                      className="flex h-6 flex-1 items-center justify-center rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] disabled:opacity-35"
                    >
                      <ArrowRight className="h-3 w-3" />
                    </button>
                  </div>
                </div>
              )
            })}
      </div>

      {thumbs.length < totalPages && (
        <div className="flex justify-center pt-1">
          <button
            type="button"
            disabled={loadingMore}
            onClick={handleLoadMore}
            className="inline-flex items-center gap-1.5 rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] px-3 py-1 text-[12px] font-medium text-[var(--text-primary)] hover:bg-[var(--bg-hover)] disabled:opacity-40"
          >
            {loadingMore && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
            {t('visual.loadMore', { shown: thumbs.length, total: totalPages })}
          </button>
        </div>
      )}
    </div>
  )
}
