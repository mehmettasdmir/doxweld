import { useEffect, useState } from 'react'
import { useI18n } from '../i18n/I18nContext'

function formatBytes(bytes) {
  if (!Number.isFinite(bytes) || bytes <= 0) return ''
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

export default function QuickDropBar({
  quickDropFile,
  compatibleCount = 0,
  onQuickDropFiles,
  onClearQuickDrop,
}) {
  const { t } = useI18n()
  const [dragging, setDragging] = useState(false)

  useEffect(() => {
    const clearDrag = () => setDragging(false)
    window.addEventListener('blur', clearDrag)
    return () => window.removeEventListener('blur', clearDrag)
  }, [])

  if (!quickDropFile) {
    return null
  }

  function handleDragOver(e) {
    if (!e.dataTransfer?.types?.includes('Files')) return
    e.preventDefault()
    e.stopPropagation()
    setDragging(true)
  }

  function handleDragLeave(e) {
    if (!e.currentTarget.contains(e.relatedTarget)) {
      setDragging(false)
    }
  }

  function handleDrop(e) {
    e.preventDefault()
    e.stopPropagation()
    setDragging(false)
    if (e.dataTransfer?.files?.length > 0) {
      onQuickDropFiles(e.dataTransfer.files)
    }
  }

  const sizeText = formatBytes(quickDropFile.size)

  return (
    <section
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
      className="flex flex-wrap items-center justify-between gap-4 rounded-[4px] border bg-[var(--bg-panel)] px-3 py-2 text-[14px]"
      style={{ borderColor: dragging ? 'var(--accent)' : 'var(--border)' }}
    >
      <div className="flex min-w-0 flex-wrap items-baseline gap-x-2 gap-y-0.5">
        <span className="text-[13px] text-[var(--text-secondary)]">
          {t('deck.selectedFileLabel')}:
        </span>
        <span className="truncate font-semibold text-[var(--text-primary)]">
          {quickDropFile.name}
        </span>
        {sizeText && (
          <span className="shrink-0 text-[13px] tabular-nums text-[var(--text-muted)]">
            {sizeText}
          </span>
        )}
        <span className="shrink-0 text-[13px] text-[var(--text-secondary)]">
          · {t('deck.compatibleCount', { count: compatibleCount })}
        </span>
      </div>
      <button
        type="button"
        onClick={onClearQuickDrop}
        aria-label={t('deck.clearFile')}
        className="shrink-0 rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] px-2.5 py-1 text-[13px] text-[var(--text-primary)] hover:bg-[var(--bg-hover)]"
      >
        {t('deck.clear')}
      </button>
    </section>
  )
}
