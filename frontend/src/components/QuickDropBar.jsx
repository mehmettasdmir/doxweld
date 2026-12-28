import { FileCheck2, Sparkles, UploadCloud, X } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { useI18n } from '../i18n/I18nContext'
import ToolIcon from './ToolIcon'

function formatBytes(bytes) {
  if (!Number.isFinite(bytes) || bytes <= 0) return ''
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

function getExtBadge(filename) {
  const idx = (filename || '').lastIndexOf('.')
  return idx >= 0 ? filename.slice(idx + 1).toUpperCase().slice(0, 5) : 'FILE'
}

export default function QuickDropBar({
  quickDropFile,
  matchingTools,
  onQuickDropFiles,
  onClearQuickDrop,
  onOpenToolWithFile,
}) {
  const { t } = useI18n()
  const inputRef = useRef(null)
  const [dragging, setDragging] = useState(false)

  useEffect(() => {
    const clearDrag = () => setDragging(false)
    window.addEventListener('blur', clearDrag)
    return () => window.removeEventListener('blur', clearDrag)
  }, [])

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

  if (quickDropFile) {
    return (
      <section
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        className="studio-card rounded-2xl p-4 transition"
        style={{
          borderColor: dragging ? 'var(--focus-ring)' : 'var(--accent-border)',
          backgroundColor: dragging ? 'var(--accent-soft)' : 'var(--bg-elevated)',
        }}
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex min-w-0 items-center gap-3">
            <div className="studio-badge-accent flex h-10 w-10 shrink-0 items-center justify-center rounded-xl text-[10px] font-bold tracking-wide">
              {getExtBadge(quickDropFile.name)}
            </div>
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2 text-[11px] font-semibold" style={{ color: 'var(--accent-text)' }}>
                <Sparkles className="h-3.5 w-3.5 shrink-0" />
                <span>{t('deck.fileDetected')}</span>
                <span className="studio-badge-ok inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[10px]">
                  <FileCheck2 className="h-3 w-3" />
                  {t('deck.fileReadyHint')}
                </span>
              </div>
              <p className="mt-0.5 truncate text-sm font-semibold text-[var(--text-primary)]">
                {quickDropFile.name}
                {quickDropFile.size > 0 && (
                  <span className="ml-2 text-xs font-normal text-[var(--text-muted)]">
                    {formatBytes(quickDropFile.size)}
                  </span>
                )}
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClearQuickDrop}
            aria-label={t('deck.clearFile')}
            title={t('deck.clear')}
            className="flex min-h-8 min-w-8 shrink-0 items-center justify-center rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-chip)] p-1.5 text-[var(--text-secondary)] transition hover:bg-[var(--bg-chip-hover)] hover:text-[var(--text-primary)]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {matchingTools.length > 0 ? (
          <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-2 md:grid-cols-3 xl:grid-cols-6">
            {matchingTools.slice(0, 6).map((tool) => (
              <button
                key={tool.id}
                type="button"
                onClick={() => onOpenToolWithFile(tool, quickDropFile)}
                className="flex items-center gap-2 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] px-2.5 py-2 text-left transition hover:border-[var(--accent-border)] hover:bg-[var(--accent-soft)]"
              >
                <ToolIcon tool={tool} size="sm" />
                <span className="truncate text-[11.5px] font-medium text-[var(--text-primary)]">
                  {tool.title}
                </span>
              </button>
            ))}
          </div>
        ) : (
          <p className="mt-2.5 text-xs" style={{ color: 'var(--warn-text)' }}>
            {t('deck.noMatch')}
          </p>
        )}
      </section>
    )
  }

  return (
    <>
      <div
        role="button"
        tabIndex={0}
        onClick={() => inputRef.current?.click()}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault()
            inputRef.current?.click()
          }
        }}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        className="flex cursor-pointer flex-col gap-3 rounded-2xl border border-dashed px-4 py-3 transition sm:flex-row sm:items-center sm:justify-between"
        style={{
          borderColor: dragging ? 'var(--focus-ring)' : 'var(--border-strong)',
          backgroundColor: dragging ? 'var(--accent-soft)' : 'var(--bg-surface)',
        }}
      >
        <div className="flex min-w-0 items-center gap-3">
          <div className="studio-badge-accent flex h-9 w-9 shrink-0 items-center justify-center rounded-xl">
            <UploadCloud className="h-4 w-4" />
          </div>
          <div className="min-w-0">
            <p className="text-[13px] font-semibold text-[var(--text-primary)]">
              {t('deck.dropTitle')}
            </p>
            <p className="mt-0.5 truncate text-xs text-[var(--text-muted)] sm:whitespace-normal">
              {t('deck.dropSubtitle')}
            </p>
          </div>
        </div>
        <span className="inline-flex shrink-0 items-center justify-center self-start rounded-xl border border-[var(--border-strong)] bg-[var(--bg-elevated)] px-3 py-1.5 text-xs font-semibold text-[var(--text-primary)] transition sm:self-center">
          {t('deck.dropCta')}
        </span>
      </div>
      <input
        ref={inputRef}
        type="file"
        multiple
        className="hidden"
        onChange={(e) => {
          if (e.target.files?.length > 0) {
            onQuickDropFiles(e.target.files)
          }
          e.target.value = ''
        }}
      />
    </>
  )
}
