import { Columns, LayoutGrid, Search, Upload, X } from 'lucide-react'
import { useRef } from 'react'
import { useI18n } from '../i18n/I18nContext'

export default function CommandBar({
  title,
  subtitle,
  query,
  onQueryChange,
  searchInputRef,
  onPickFile,
  showViewSwitch = false,
  layoutPreference = 'matrix',
  onChangeLayout,
}) {
  const { t } = useI18n()
  const fileRef = useRef(null)

  return (
    <header className="sticky top-0 z-20 flex flex-wrap items-center justify-between gap-3 border-b border-[var(--border-subtle)] bg-[var(--bg-surface)]/92 px-4 py-3.5 backdrop-blur-md sm:px-6">
      <div className="min-w-0">
        <h2 className="truncate text-[19px] font-bold tracking-tight text-[var(--text-primary)]">
          {title}
        </h2>
        <p className="mt-0.5 text-xs text-[var(--text-muted)]">{subtitle}</p>
      </div>

      <div className="flex flex-1 flex-wrap items-center justify-end gap-2 sm:flex-initial">
        <div className="relative w-full min-w-[200px] max-w-xs sm:w-64">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[var(--text-muted)]" />
          <input
            ref={searchInputRef}
            type="text"
            value={query}
            onChange={(e) => onQueryChange(e.target.value)}
            placeholder={t('commandBar.searchPlaceholder')}
            aria-label={t('commandBar.searchAriaLabel')}
            className="studio-input w-full rounded-xl py-2 pl-9 pr-14 text-xs transition"
          />
          {query ? (
            <button
              type="button"
              onClick={() => onQueryChange('')}
              className="absolute right-1.5 top-1/2 flex min-h-7 min-w-7 -translate-y-1/2 items-center justify-center rounded-md p-1 text-[var(--text-muted)] hover:bg-[var(--bg-chip)] hover:text-[var(--text-primary)]"
              aria-label={t('commandBar.clearSearch')}
            >
              <X className="h-3.5 w-3.5" />
            </button>
          ) : (
            <kbd className="studio-kbd pointer-events-none absolute right-2.5 top-1/2 hidden -translate-y-1/2 rounded px-1.5 py-0.5 text-[9.5px] font-medium sm:inline-block">
              Ctrl K
            </kbd>
          )}
        </div>

        {showViewSwitch && (
          <div
            role="group"
            aria-label={t('commandBar.viewSwitchLabel')}
            className="hidden items-center rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-input)] p-0.5 sm:flex"
          >
            <button
              type="button"
              onClick={() => onChangeLayout?.('matrix')}
              aria-pressed={layoutPreference === 'matrix'}
              title={t('commandBar.viewMatrix')}
              aria-label={t('commandBar.viewMatrix')}
              className={`flex h-7 w-7 items-center justify-center rounded-lg transition ${
                layoutPreference === 'matrix'
                  ? 'bg-[var(--accent-soft)] text-[var(--accent-text)]'
                  : 'text-[var(--text-muted)] hover:text-[var(--text-primary)]'
              }`}
            >
              <Columns className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              onClick={() => onChangeLayout?.('cards')}
              aria-pressed={layoutPreference === 'cards'}
              title={t('commandBar.viewCards')}
              aria-label={t('commandBar.viewCards')}
              className={`flex h-7 w-7 items-center justify-center rounded-lg transition ${
                layoutPreference === 'cards'
                  ? 'bg-[var(--accent-soft)] text-[var(--accent-text)]'
                  : 'text-[var(--text-muted)] hover:text-[var(--text-primary)]'
              }`}
            >
              <LayoutGrid className="h-3.5 w-3.5" />
            </button>
          </div>
        )}

        <button
          type="button"
          onClick={() => fileRef.current?.click()}
          className="inline-flex shrink-0 items-center gap-2 rounded-xl bg-[var(--accent)] px-3.5 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-[var(--accent-hover)] active:scale-[0.98]"
        >
          <Upload className="h-3.5 w-3.5" />
          <span className="hidden sm:inline">{t('commandBar.selectFile')}</span>
        </button>
        <input
          ref={fileRef}
          type="file"
          className="hidden"
          onChange={(e) => {
            const chosen = e.target.files?.[0]
            if (chosen) onPickFile(chosen)
            e.target.value = ''
          }}
        />
      </div>
    </header>
  )
}
