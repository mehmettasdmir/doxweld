import { memo, useMemo } from 'react'
import { RefreshCw } from 'lucide-react'
import { useI18n } from '../i18n/I18nContext'
import BrandMark from './BrandMark'

function getShortVersion(raw, fallback) {
  if (!raw) return fallback
  const match = raw.match(/\d+\.\d+(\.\d+)?(\.\d+)?/)
  return match ? `v${match[0]}` : raw
}

function StatusRow({ label, ready, detail }) {
  return (
    <div className="flex items-center justify-between gap-2 px-2 py-0.5 text-[12px]">
      <span className="truncate text-[var(--text-secondary)]">{label}</span>
      <span
        className="shrink-0 tabular-nums"
        style={{ color: ready ? 'var(--text-primary)' : 'var(--text-muted)' }}
      >
        {detail}
      </span>
    </div>
  )
}

function Sidebar({
  categories,
  tools,
  activeCategory,
  onSelectCategory,
  health,
  error,
  loading,
  onRefresh,
  onOpenUpdates,
  updateAvailable,
  theme = 'dark',
  onToggleTheme,
}) {
  const { lang, setLang, t } = useI18n()
  const externalTools = health?.external_tools || {}
  const lo = externalTools.libreoffice
  const ms = externalTools.ms_office
  const gs = externalTools.ghostscript
  const engineReady = Boolean(health)
  const engineDetail = health ? t('sidebar.active') : error ? t('sidebar.error') : t('sidebar.starting')
  const loDetail = lo?.available ? getShortVersion(lo.version, t('sidebar.ready')) : t('sidebar.missing')
  const gsDetail = gs?.available ? getShortVersion(gs.version, t('sidebar.ready')) : t('sidebar.missing')
  const categoryCounts = useMemo(() => {
    const map = new Map()
    for (const tool of tools) {
      map.set(tool.categoryId, (map.get(tool.categoryId) || 0) + 1)
    }
    return map
  }, [tools])

  return (
    <aside className="flex w-full shrink-0 flex-col border-b border-[var(--border)] bg-[var(--bg-panel)] lg:h-screen lg:w-[216px] lg:border-r lg:border-b-0">
      <div className="flex h-12 shrink-0 items-center justify-between gap-2 border-b border-[var(--border)] px-4">
        <div className="flex min-w-0 items-center gap-2">
          <BrandMark className="h-5 w-5 shrink-0" />
          <h1 className="truncate text-[16px] font-semibold text-[var(--text-primary)]">
            {t('meta.appName')}
          </h1>
        </div>
        <button
          type="button"
          onClick={onRefresh}
          title={t('sidebar.refreshTitle')}
          aria-label={t('sidebar.refreshTitle')}
          className="flex h-7 w-7 shrink-0 items-center justify-center rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)] lg:hidden"
        >
          <RefreshCw className="h-3.5 w-3.5" />
        </button>
      </div>

      <nav className="flex-1 overflow-x-auto p-2 lg:overflow-x-visible lg:overflow-y-auto">
        <div className="flex items-center gap-1 lg:flex-col lg:items-stretch lg:gap-0.5">
          <button
            type="button"
            onClick={() => onSelectCategory('all')}
            aria-current={activeCategory === 'all' ? 'page' : undefined}
            className={`flex shrink-0 items-center justify-between gap-2 whitespace-nowrap rounded-[4px] py-2 text-left text-[14px] lg:w-full ${
              activeCategory === 'all'
                ? 'border-l-2 border-[var(--accent)] bg-[var(--bg-canvas)] pl-[6px] pr-2 font-semibold text-[var(--accent)]'
                : 'px-2 text-[var(--text-primary)] hover:bg-[var(--bg-hover)]'
            }`}
          >
            <span className="truncate">{t('sidebar.allTools')}</span>
            <span className="shrink-0 text-[12px] tabular-nums text-[var(--text-muted)]">
              {tools.length}
            </span>
          </button>

          <div className="my-2 hidden border-t border-[var(--border)] lg:block" />

          {categories.map((cat) => {
            const count = categoryCounts.get(cat.id) || 0
            const active = activeCategory === cat.id
            return (
              <button
                key={cat.id}
                type="button"
                onClick={() => onSelectCategory(cat.id)}
                aria-current={active ? 'page' : undefined}
                className={`flex shrink-0 items-center justify-between gap-2 whitespace-nowrap rounded-[4px] py-2 text-left text-[14px] lg:w-full ${
                  active
                    ? 'border-l-2 border-[var(--accent)] bg-[var(--bg-canvas)] pl-[6px] pr-2 font-semibold text-[var(--accent)]'
                    : 'px-2 text-[var(--text-primary)] hover:bg-[var(--bg-hover)]'
                }`}
              >
                <span className="truncate">{cat.shortTitle || cat.title}</span>
                <span className="shrink-0 text-[12px] tabular-nums text-[var(--text-muted)]">
                  {count}
                </span>
              </button>
            )
          })}
        </div>
      </nav>

      <div className="shrink-0 space-y-2 border-t border-[var(--border)] p-2">
        <div className="hidden lg:block">
          <div className="mb-1 flex items-center justify-between px-2">
            <span className="text-[12px] font-medium text-[var(--text-secondary)]">
              {t('sidebar.statusTitle')}
            </span>
            <button
              type="button"
              onClick={onRefresh}
              disabled={loading}
              title={t('sidebar.refreshTitle')}
              aria-label={t('sidebar.refreshTitle')}
              className="flex h-6 w-6 items-center justify-center rounded-[4px] text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)] disabled:opacity-50"
            >
              <RefreshCw className="h-3.5 w-3.5" />
            </button>
          </div>
          <StatusRow label={t('sidebar.localEngine')} ready={engineReady} detail={engineDetail} />
          <StatusRow label="LibreOffice" ready={Boolean(lo?.available)} detail={loDetail} />
          {ms?.available && (
            <StatusRow label="MS Office" ready detail={ms.version || t('sidebar.ready')} />
          )}
          <StatusRow label="Ghostscript" ready={Boolean(gs?.available)} detail={gsDetail} />
        </div>

        <div className="flex items-center justify-between gap-2 px-2 lg:border-t lg:border-[var(--border)] lg:pt-2">
          <div
            role="group"
            aria-label={t('sidebar.langSwitchLabel')}
            className="flex items-center gap-1"
          >
            <button
              type="button"
              onClick={() => setLang('tr')}
              aria-pressed={lang === 'tr'}
              className={`rounded-[4px] px-2 py-1 text-[12px] ${
                lang === 'tr'
                  ? 'bg-[var(--accent)] font-medium text-[var(--accent-fg)]'
                  : 'text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]'
              }`}
            >
              {t('sidebar.langTr')}
            </button>
            <button
              type="button"
              onClick={() => setLang('en')}
              aria-pressed={lang === 'en'}
              className={`rounded-[4px] px-2 py-1 text-[12px] ${
                lang === 'en'
                  ? 'bg-[var(--accent)] font-medium text-[var(--accent-fg)]'
                  : 'text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]'
              }`}
            >
              {t('sidebar.langEn')}
            </button>
          </div>

          <button
            type="button"
            onClick={onToggleTheme}
            aria-label={t('sidebar.toggleTheme')}
            className="rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] px-2 py-1 text-[12px] text-[var(--text-primary)] hover:bg-[var(--bg-hover)]"
          >
            {theme === 'dark' ? t('sidebar.themeLight') : t('sidebar.themeDark')}
          </button>
        </div>

        <button
          type="button"
          onClick={onOpenUpdates}
          className="flex w-full items-center justify-between gap-2 rounded-[4px] px-2 py-1.5 text-left text-[12px] text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]"
        >
          <span className="truncate">
            {updateAvailable ? t('sidebar.updateReady') : t('sidebar.checkUpdates')}
          </span>
          <span className="shrink-0 tabular-nums text-[var(--text-muted)]">
            v{health?.version || '1.0.3'}
          </span>
        </button>
      </div>
    </aside>
  )
}

export default memo(Sidebar)
