import { Search, X } from 'lucide-react'
import { useRef } from 'react'
import { useI18n } from '../i18n/I18nContext'

export default function CommandBar({
  title,
  count,
  query,
  onQueryChange,
  searchInputRef,
  fileInputRef,
  onPickFiles,
}) {
  const { t } = useI18n()
  const localFileRef = useRef(null)
  const fileRef = fileInputRef || localFileRef

  return (
    <header className="flex h-12 shrink-0 items-center justify-between gap-4 border-b border-[var(--border)] bg-[var(--bg-canvas)] px-4">
      <div className="flex min-w-0 items-baseline gap-2">
        <h2 className="truncate text-[18px] font-semibold text-[var(--text-primary)]">
          {title}
        </h2>
        <span className="shrink-0 text-[13px] tabular-nums text-[var(--text-muted)]">
          {count}
        </span>
      </div>

      <div className="flex shrink-0 items-center gap-2">
        <div className="relative w-48 sm:w-80">
          <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[var(--text-muted)]" />
          <input
            ref={searchInputRef}
            type="text"
            value={query}
            onChange={(e) => onQueryChange(e.target.value)}
            placeholder={t('commandBar.searchPlaceholder')}
            aria-label={t('commandBar.searchAriaLabel')}
            className="h-8 w-full rounded-[4px] border border-[var(--border)] bg-[var(--bg-input)] pl-8 pr-8 text-[14px] text-[var(--text-primary)] placeholder:text-[var(--text-muted)] focus:border-[var(--accent)]"
          />
          {query && (
            <button
              type="button"
              onClick={() => onQueryChange('')}
              className="absolute right-1 top-1/2 flex h-6 w-6 -translate-y-1/2 items-center justify-center rounded-[4px] text-[var(--text-muted)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]"
              aria-label={t('commandBar.clearSearch')}
            >
              <X className="h-3.5 w-3.5" />
            </button>
          )}
        </div>

        <button
          type="button"
          onClick={() => fileRef.current?.click()}
          className="inline-flex h-8 shrink-0 items-center justify-center rounded-[4px] bg-[var(--accent)] px-3 text-[14px] font-medium text-[var(--accent-fg)] hover:bg-[var(--accent-hover)]"
        >
          {t('commandBar.selectFile')}
        </button>
        <input
          ref={fileRef}
          type="file"
          multiple
          className="hidden"
          onChange={(e) => {
            if (e.target.files?.length > 0) {
              onPickFiles(e.target.files)
            }
            e.target.value = ''
          }}
        />
      </div>
    </header>
  )
}
