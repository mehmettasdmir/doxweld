import { AlertTriangle, ChevronLeft, ChevronRight, Loader2 } from 'lucide-react'
import { useEffect, useState } from 'react'
import { fetchComparePreview } from '../api/client'
import { useI18n } from '../i18n/I18nContext'

export default function PdfCompareViewer({ fileA, fileB }) {
  const { t } = useI18n()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [pageIndex, setPageIndex] = useState(0)
  const [viewMode, setViewMode] = useState('diff')

  useEffect(() => {
    let active = true
    if (!fileA || !fileB) {
      setData(null)
      return undefined
    }
    const controller = new AbortController()
    setLoading(true)
    setError('')
    setPageIndex(0)
    fetchComparePreview(fileA, fileB, controller.signal)
      .then((res) => {
        if (active) setData(res)
      })
      .catch((err) => {
        if (!active || err?.name === 'AbortError') return
        setError(err.message || t('compare.failed'))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
      controller.abort()
    }
  }, [fileA, fileB])

  if (loading) {
    return (
      <div className="flex items-center gap-2 rounded-[4px] border border-[var(--border)] bg-[var(--bg-panel)] p-4 text-[13px] text-[var(--text-secondary)]">
        <Loader2 className="h-4 w-4 animate-spin" />
        <span>{t('compare.loading')}</span>
      </div>
    )
  }

  if (error) {
    return (
      <div role="alert" className="studio-badge-err flex items-start gap-2 rounded-[4px] p-3 text-[13px] break-words [overflow-wrap:anywhere]">
        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
        <span className="min-w-0">{error}</span>
      </div>
    )
  }

  if (!data || !Array.isArray(data.pages) || data.pages.length === 0) {
    return null
  }

  const safeIndex = Math.min(pageIndex, data.pages.length - 1)
  const current = data.pages[safeIndex]

  return (
    <div className="space-y-3 rounded-[4px] border border-[var(--border)] bg-[var(--bg-panel)] p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="text-[13px] font-medium text-[var(--text-primary)]">
          {t('compare.summary', {
            similarity: data.similarity_pct,
            changed: data.changed_pages,
            identical: data.identical_pages,
          })}
        </div>
        <div className="inline-flex overflow-hidden rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)]">
          <button
            type="button"
            onClick={() => setViewMode('diff')}
            className={`h-7 px-2.5 text-[12px] font-medium ${
              viewMode === 'diff'
                ? 'bg-[var(--accent)] text-[var(--accent-fg)]'
                : 'text-[var(--text-secondary)] hover:bg-[var(--bg-hover)]'
            }`}
          >
            {t('compare.viewDiff')}
          </button>
          <button
            type="button"
            onClick={() => setViewMode('side')}
            className={`h-7 border-l border-[var(--border)] px-2.5 text-[12px] font-medium ${
              viewMode === 'side'
                ? 'bg-[var(--accent)] text-[var(--accent-fg)]'
                : 'text-[var(--text-secondary)] hover:bg-[var(--bg-hover)]'
            }`}
          >
            {t('compare.viewSideBySide')}
          </button>
        </div>
      </div>

      {data.truncated && (
        <p className="text-[12px] text-[var(--text-muted)]">{t('compare.truncated')}</p>
      )}

      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            disabled={safeIndex === 0}
            onClick={() => setPageIndex((prev) => Math.max(0, prev - 1))}
            aria-label={t('visual.prevPage')}
            className="flex h-7 w-7 items-center justify-center rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] disabled:opacity-40"
          >
            <ChevronLeft className="h-4 w-4" />
          </button>
          <span className="min-w-[68px] text-center text-[12px] font-medium tabular-nums text-[var(--text-primary)]">
            {current.page} / {data.pages.length}
          </span>
          <button
            type="button"
            disabled={safeIndex >= data.pages.length - 1}
            onClick={() => setPageIndex((prev) => Math.min(data.pages.length - 1, prev + 1))}
            aria-label={t('visual.nextPage')}
            className="flex h-7 w-7 items-center justify-center rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] disabled:opacity-40"
          >
            <ChevronRight className="h-4 w-4" />
          </button>
        </div>

        <span
          className={`rounded-[4px] px-2 py-0.5 text-[12px] font-medium ${
            current.changed ? 'studio-badge-warn' : 'studio-badge-ok'
          }`}
        >
          {current.changed
            ? t('compare.pageStatusChanged', { pct: current.pixel_diff_pct })
            : t('compare.pageStatusSame')}
        </span>
      </div>

      {viewMode === 'diff' ? (
        <div className="space-y-1">
          <p className="text-[12px] text-[var(--text-muted)]">{t('compare.diffLabel')}</p>
          <div className="overflow-hidden rounded-[4px] border border-[var(--border)] bg-[#ffffff]">
            <img src={current.image_diff} alt={t('compare.diffLabel')} className="block max-h-[380px] w-full object-contain" />
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
          <div className="space-y-1">
            <p className="text-[12px] text-[var(--text-muted)]">{t('compare.docA')}</p>
            <div className="overflow-hidden rounded-[4px] border border-[var(--border)] bg-[#ffffff]">
              <img src={current.image_a} alt={t('compare.docA')} className="block max-h-[340px] w-full object-contain" />
            </div>
          </div>
          <div className="space-y-1">
            <p className="text-[12px] text-[var(--text-muted)]">{t('compare.docB')}</p>
            <div className="overflow-hidden rounded-[4px] border border-[var(--border)] bg-[#ffffff]">
              <img src={current.image_b} alt={t('compare.docB')} className="block max-h-[340px] w-full object-contain" />
            </div>
          </div>
        </div>
      )}

      <div className="rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] p-2.5 text-[12px]">
        {current.removed_lines.length === 0 && current.added_lines.length === 0 ? (
          <p className="text-[var(--text-muted)]">{t('compare.noTextDiff')}</p>
        ) : (
          <div className="max-h-36 space-y-2 overflow-y-auto overflow-x-hidden break-words [overflow-wrap:anywhere]">
            {current.removed_lines.length > 0 && (
              <div>
                <p className="font-medium text-[var(--err-text)]">{t('compare.removedLines')}</p>
                {current.removed_lines.slice(0, 12).map((line, idx) => (
                  <p key={`r-${idx}`} className="font-mono text-[11px] text-[var(--text-secondary)]">
                    - {line}
                  </p>
                ))}
              </div>
            )}
            {current.added_lines.length > 0 && (
              <div>
                <p className="font-medium text-[var(--ok-text)]">{t('compare.addedLines')}</p>
                {current.added_lines.slice(0, 12).map((line, idx) => (
                  <p key={`a-${idx}`} className="font-mono text-[11px] text-[var(--text-secondary)]">
                    + {line}
                  </p>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
