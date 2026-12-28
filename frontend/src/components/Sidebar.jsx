import {
  ArrowUpCircle,
  Briefcase,
  FolderOutput,
  Layers,
  LayoutGrid,
  Lock,
  Moon,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Sun,
  Wrench,
} from 'lucide-react'
import { useI18n } from '../i18n/I18nContext'
import BrandMark from './BrandMark'
import ToolIcon from './ToolIcon'

const CATEGORY_ICONS = {
  'office-to-pdf': Briefcase,
  'other-to-pdf': Layers,
  'pdf-to-other': FolderOutput,
  'organize-security': ShieldCheck,
  'pdf-tools': Wrench,
}

const CATEGORY_DOTS = {
  'office-to-pdf': '#2563eb',
  'other-to-pdf': '#9333ea',
  'pdf-to-other': '#0891b2',
  'organize-security': '#0d9488',
  'pdf-tools': '#e04428',
}

const PINNED_IDS = ['merge-pdf', 'compress-pdf', 'organize-pdf', 'sign-pdf']

function getShortVersion(raw, fallback) {
  if (!raw) return fallback
  const match = raw.match(/\d+\.\d+(\.\d+)?(\.\d+)?/)
  return match ? `v${match[0]}` : raw
}

function StatusRow({ label, ready, detail }) {
  return (
    <div className="flex items-center justify-between text-[11px]">
      <span className="text-[var(--text-muted)]">{label}</span>
      <span
        className="inline-flex items-center gap-1.5 font-medium"
        style={{ color: ready ? 'var(--ok-text)' : 'var(--warn-text)' }}
      >
        <span
          className="h-1.5 w-1.5 rounded-full"
          style={{ backgroundColor: ready ? 'var(--ok-dot)' : 'var(--warn-dot)' }}
        />
        {detail}
      </span>
    </div>
  )
}

function CompactStatusPill({ label, ready, detail }) {
  return (
    <span
      title={`${label}: ${detail}`}
      aria-label={`${label}: ${detail}`}
      className={`inline-flex shrink-0 items-center gap-1 rounded-md px-1.5 py-0.5 text-[10px] font-medium ${
        ready ? 'studio-badge-ok' : 'studio-badge-warn'
      }`}
    >
      <span
        className="h-1.5 w-1.5 rounded-full"
        style={{ backgroundColor: ready ? 'var(--ok-dot)' : 'var(--warn-dot)' }}
      />
      <span>{label}</span>
    </span>
  )
}

export default function Sidebar({
  categories,
  tools,
  activeCategory,
  onSelectCategory,
  onSelectTool,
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
  const pinnedTools = PINNED_IDS.map((id) => tools.find((tool) => tool.id === id)).filter(Boolean)

  return (
    <aside className="flex w-full shrink-0 flex-col border-b border-[var(--border-subtle)] bg-[var(--bg-rail)] lg:sticky lg:top-0 lg:h-screen lg:w-64 lg:border-r lg:border-b-0">
      <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-3.5 lg:py-4">
        <div className="flex min-w-0 items-center gap-2.5">
          <BrandMark className="h-9 w-9 shrink-0 drop-shadow-sm" />
          <div className="min-w-0">
            <div className="flex items-center gap-1.5">
              <h1 className="truncate text-[15px] font-bold tracking-tight text-[var(--text-primary)]">
                {t('meta.appName')}
              </h1>
              <span className="studio-kbd rounded px-1 py-0.5 text-[9px] font-semibold">
                v{health?.version || '1.0.0'}
              </span>
            </div>
            <p className="truncate text-[10.5px] font-medium text-[var(--text-muted)]">
              {t('meta.tagline')}
            </p>
          </div>
        </div>

        <div className="flex shrink-0 items-center gap-1.5">
          <div className="flex items-center gap-1 lg:hidden">
            <CompactStatusPill label={t('sidebar.shortEngine')} ready={engineReady} detail={engineDetail} />
            <CompactStatusPill label="LO" ready={Boolean(lo?.available)} detail={loDetail} />
            {ms?.available && (
              <CompactStatusPill label="MSO" ready detail={ms.version || t('sidebar.ready')} />
            )}
            <CompactStatusPill label="GS" ready={Boolean(gs?.available)} detail={gsDetail} />
          </div>

          <button
            type="button"
            onClick={onOpenUpdates}
            title={updateAvailable ? t('sidebar.updateReady') : t('sidebar.checkUpdates')}
            aria-label={updateAvailable ? t('sidebar.updateReady') : t('sidebar.checkUpdates')}
            className="relative flex h-7 w-7 items-center justify-center rounded-lg border border-[var(--border-strong)] bg-[var(--bg-elevated)] text-[var(--text-secondary)] transition hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)] lg:hidden"
          >
            <ArrowUpCircle className="h-3.5 w-3.5" style={updateAvailable ? { color: 'var(--accent)' } : undefined} />
            {updateAvailable && (
              <span
                className="absolute -top-0.5 -right-0.5 h-2 w-2 rounded-full"
                style={{ backgroundColor: 'var(--accent)' }}
              />
            )}
          </button>

          <button
            type="button"
            onClick={onRefresh}
            title={t('sidebar.refreshTitle')}
            aria-label={t('sidebar.refreshTitle')}
            className="flex h-7 w-7 items-center justify-center rounded-lg border border-[var(--border-strong)] bg-[var(--bg-elevated)] text-[var(--text-secondary)] transition hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)] lg:hidden"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      <div className="flex items-center justify-between gap-1.5 border-b border-[var(--border-subtle)] px-4 pb-3">
        <div
          role="group"
          aria-label={t('sidebar.langSwitchLabel')}
          className="flex items-center rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-input)] p-0.5 text-[10px] font-semibold"
        >
          <button
            type="button"
            onClick={() => setLang('tr')}
            aria-pressed={lang === 'tr'}
            className={`min-h-6 rounded-md px-2.5 py-0.5 transition ${
              lang === 'tr'
                ? 'bg-[var(--accent)] text-white shadow-sm'
                : 'text-[var(--text-muted)] hover:text-[var(--text-primary)]'
            }`}
          >
            TR
          </button>
          <button
            type="button"
            onClick={() => setLang('en')}
            aria-pressed={lang === 'en'}
            className={`min-h-6 rounded-md px-2.5 py-0.5 transition ${
              lang === 'en'
                ? 'bg-[var(--accent)] text-white shadow-sm'
                : 'text-[var(--text-muted)] hover:text-[var(--text-primary)]'
            }`}
          >
            EN
          </button>
        </div>

        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={onToggleTheme}
            title={theme === 'dark' ? t('sidebar.themeLight') : t('sidebar.themeDark')}
            aria-label={t('sidebar.toggleTheme')}
            className="inline-flex h-7 items-center gap-1.5 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] px-2 text-[10.5px] font-medium text-[var(--text-secondary)] transition hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]"
          >
            {theme === 'dark' ? <Sun className="h-3.5 w-3.5" /> : <Moon className="h-3.5 w-3.5" />}
            <span>{theme === 'dark' ? t('sidebar.themeLight') : t('sidebar.themeDark')}</span>
          </button>
          <button
            type="button"
            onClick={onRefresh}
            title={t('sidebar.refreshTitle')}
            aria-label={t('sidebar.refreshTitle')}
            className="hidden h-7 w-7 items-center justify-center rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-elevated)] text-[var(--text-secondary)] transition hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)] lg:flex"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      <nav className="flex-1 overflow-x-auto px-3 py-3 lg:space-y-5 lg:overflow-x-visible lg:overflow-y-auto">
        <div className="flex items-center gap-1.5 lg:block lg:space-y-1">
          <button
            type="button"
            onClick={() => onSelectCategory('all')}
            aria-current={activeCategory === 'all' ? 'page' : undefined}
            className={`flex shrink-0 items-center justify-between gap-2 whitespace-nowrap rounded-xl px-3 py-2 text-xs font-semibold transition lg:w-full ${
              activeCategory === 'all'
                ? 'bg-[var(--accent-soft)] text-[var(--text-primary)] ring-1 ring-[var(--accent-border)]'
                : 'text-[var(--text-secondary)] hover:bg-[var(--bg-chip)] hover:text-[var(--text-primary)]'
            }`}
          >
            <span className="flex items-center gap-2">
              <LayoutGrid
                className="h-4 w-4 shrink-0"
                style={activeCategory === 'all' ? { color: 'var(--accent)' } : undefined}
              />
              {t('sidebar.allTools')}
            </span>
            <span className="rounded-md bg-[var(--bg-chip)] px-1.5 py-0.5 text-[10px] font-semibold tabular-nums text-[var(--text-secondary)]">
              {tools.length}
            </span>
          </button>

          <p className="hidden px-3 pt-3 pb-1 text-[10px] font-bold uppercase tracking-wider text-[var(--text-muted)] lg:block">
            {t('sidebar.categories')}
          </p>

          {categories.map((cat) => {
            const Icon = CATEGORY_ICONS[cat.id] || LayoutGrid
            const dotColor = CATEGORY_DOTS[cat.id] || '#e04428'
            const count = tools.filter((tool) => tool.categoryId === cat.id).length
            const active = activeCategory === cat.id
            return (
              <button
                key={cat.id}
                type="button"
                onClick={() => onSelectCategory(cat.id)}
                aria-current={active ? 'page' : undefined}
                className={`flex shrink-0 items-center justify-between gap-2 whitespace-nowrap rounded-xl px-3 py-2 text-xs font-medium transition lg:w-full ${
                  active
                    ? 'bg-[var(--accent-soft)] text-[var(--text-primary)] ring-1 ring-[var(--accent-border)]'
                    : 'text-[var(--text-secondary)] hover:bg-[var(--bg-chip)] hover:text-[var(--text-primary)]'
                }`}
              >
                <span className="flex items-center gap-2 lg:min-w-0">
                  <span className="h-2 w-2 shrink-0 rounded-full" style={{ backgroundColor: dotColor }} />
                  <Icon className="hidden h-3.5 w-3.5 shrink-0 opacity-75 lg:hidden" />
                  <span className="lg:truncate">{cat.shortTitle || cat.title}</span>
                </span>
                <span className="rounded-md bg-[var(--bg-chip)] px-1.5 py-0.5 text-[10px] tabular-nums text-[var(--text-muted)]">
                  {count}
                </span>
              </button>
            )
          })}
        </div>

        <div className="hidden space-y-1 lg:block">
          <p className="flex items-center gap-1.5 px-3 pb-1 text-[10px] font-bold uppercase tracking-wider text-[var(--text-muted)]">
            <Sparkles className="h-3 w-3" style={{ color: 'var(--accent)' }} />
            {t('sidebar.quickAccess')}
          </p>
          {pinnedTools.map((tool) => (
            <button
              key={tool.id}
              type="button"
              onClick={() => onSelectTool(tool)}
              className="flex w-full items-center gap-2.5 rounded-xl px-2.5 py-1.5 text-left text-xs font-medium text-[var(--text-secondary)] transition hover:bg-[var(--bg-chip)] hover:text-[var(--text-primary)]"
            >
              <ToolIcon tool={tool} size="sm" />
              <span className="truncate">{tool.title}</span>
            </button>
          ))}
        </div>
      </nav>

      <div className="hidden border-t border-[var(--border-subtle)] p-3 lg:block">
        <div className="studio-card space-y-2 rounded-xl p-3">
          <StatusRow label={t('sidebar.localEngine')} ready={engineReady} detail={engineDetail} />
          <StatusRow label="LibreOffice" ready={Boolean(lo?.available)} detail={loDetail} />
          {ms?.available && (
            <StatusRow label="MS Office" ready detail={ms.version || t('sidebar.ready')} />
          )}
          <StatusRow label="Ghostscript" ready={Boolean(gs?.available)} detail={gsDetail} />
          <div className="flex items-center gap-1.5 border-t border-[var(--border-subtle)] pt-2 text-[10px] text-[var(--text-muted)]">
            <Lock className="h-3 w-3 shrink-0" style={{ color: 'var(--ok-dot)' }} />
            <span>{t('sidebar.offlineNote')}</span>
          </div>
          <button
            type="button"
            onClick={onOpenUpdates}
            className={`flex w-full items-center justify-between gap-2 rounded-lg px-2.5 py-1.5 text-[11px] font-semibold transition ${
              updateAvailable
                ? 'studio-badge-accent hover:opacity-90'
                : 'border border-[var(--border-subtle)] bg-[var(--bg-chip)] text-[var(--text-secondary)] hover:bg-[var(--bg-chip-hover)] hover:text-[var(--text-primary)]'
            }`}
          >
            <span className="flex items-center gap-1.5">
              <ArrowUpCircle className="h-3.5 w-3.5 shrink-0" />
              {updateAvailable ? t('sidebar.updateReady') : t('sidebar.checkUpdates')}
            </span>
            {updateAvailable && (
              <span className="h-2 w-2 rounded-full" style={{ backgroundColor: 'var(--accent)' }} />
            )}
          </button>
        </div>
      </div>
    </aside>
  )
}
