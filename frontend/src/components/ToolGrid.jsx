import { ChevronRight } from 'lucide-react'
import { useI18n } from '../i18n/I18nContext'
import ToolIcon from './ToolIcon'

const CATEGORY_DOTS = {
  'office-to-pdf': '#2563eb',
  'other-to-pdf': '#9333ea',
  'pdf-to-other': '#0891b2',
  'organize-security': '#0d9488',
  'pdf-tools': '#e04428',
}

function getEngineInfo(tool, externalTools, t) {
  if (tool.requiresTool === 'libreoffice') {
    const ok = Boolean(externalTools.libreoffice?.available)
    return {
      text: ok ? t('engines.libreoffice') : t('engines.libreofficeRequired'),
      badge: ok ? 'studio-badge-ok' : 'studio-badge-warn',
    }
  }
  if (tool.requiresTool === 'ghostscript') {
    const ok = Boolean(externalTools.ghostscript?.available)
    return {
      text: ok ? t('engines.ghostscript') : t('engines.ghostscriptRequired'),
      badge: ok ? 'studio-badge-ok' : 'studio-badge-warn',
    }
  }
  if (tool.optionalTool === 'ghostscript' && externalTools.ghostscript?.available) {
    return {
      text: t('engines.ghostscript'),
      badge: 'studio-badge-ok',
    }
  }
  if (tool.optionalTool === 'office') {
    if (externalTools.libreoffice?.available) {
      return { text: t('engines.libreoffice'), badge: 'studio-badge-ok' }
    }
    if (externalTools.ms_office?.available) {
      return { text: t('engines.msOffice'), badge: 'studio-badge-ok' }
    }
    return { text: t('engines.officeFallback'), badge: 'studio-badge-info' }
  }
  if (tool.optionalTool === 'libreoffice') {
    const ok = Boolean(externalTools.libreoffice?.available)
    return {
      text: ok ? t('engines.dxfAndDwgReady') : t('engines.dxfOfflineDwgOptional'),
      badge: ok ? 'studio-badge-ok' : 'studio-badge-info',
    }
  }
  return { text: t('engines.offline'), badge: 'studio-badge-info' }
}

function getFormats(accept) {
  if (!accept) return []
  return accept
    .split(',')
    .map((item) => item.trim().toLowerCase())
    .filter(Boolean)
    .slice(0, 4)
}

export default function ToolGrid({
  categories,
  tools,
  health,
  viewMode = 'matrix',
  showCategoryBadge = false,
  onSelectTool,
  onHoverTool,
  highlightedIds,
}) {
  const { t } = useI18n()
  const externalTools = health?.external_tools || {}

  if (tools.length === 0) {
    return (
      <div className="studio-card rounded-2xl py-16 text-center text-sm text-[var(--text-muted)]">
        {t('grid.empty')}
      </div>
    )
  }

  if (viewMode === 'cards') {
    return (
      <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2 xl:grid-cols-3">
        {tools.map((tool) => {
          const engine = getEngineInfo(tool, externalTools, t)
          const formats = getFormats(tool.accept)
          const isHighlighted = highlightedIds?.has(tool.id)
          const categoryLabel = showCategoryBadge
            ? categories.find((cat) => cat.id === tool.categoryId)?.shortTitle
            : null
          return (
            <button
              key={tool.id}
              type="button"
              onClick={() => onSelectTool(tool)}
              onMouseEnter={() => onHoverTool?.(tool)}
              onMouseLeave={() => onHoverTool?.(null)}
              onFocus={() => onHoverTool?.(tool)}
              onBlur={() => onHoverTool?.(null)}
              className="studio-card group flex flex-col justify-between gap-3 rounded-2xl p-4 text-left transition duration-150 hover:bg-[var(--bg-hover)] active:scale-[0.99]"
              style={
                isHighlighted
                  ? { borderColor: 'var(--accent-border)', backgroundColor: 'var(--accent-soft)' }
                  : undefined
              }
            >
              <div className="flex items-start gap-3.5">
                <ToolIcon tool={tool} size="lg" />
                <div className="min-w-0 flex-1">
                  <div className="flex items-center justify-between gap-2">
                    <h3 className="truncate text-[13.5px] font-semibold text-[var(--text-primary)]">
                      {tool.title}
                    </h3>
                    <ChevronRight className="h-4 w-4 shrink-0 text-[var(--text-muted)] transition group-hover:translate-x-0.5 group-hover:text-[var(--text-primary)]" />
                  </div>
                  <p className="mt-1 line-clamp-2 text-xs leading-relaxed text-[var(--text-secondary)]">
                    {tool.description}
                  </p>
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-1.5 border-t border-[var(--border-subtle)] pt-2.5">
                {categoryLabel && (
                  <span className="rounded-md bg-[var(--bg-chip)] px-1.5 py-0.5 text-[10px] font-semibold text-[var(--text-secondary)]">
                    {categoryLabel}
                  </span>
                )}
                {formats.map((ext) => (
                  <span
                    key={ext}
                    className="rounded-md bg-[var(--bg-chip)] px-1.5 py-0.5 text-[10px] font-medium text-[var(--text-secondary)]"
                  >
                    {ext}
                  </span>
                ))}
                <span className={`ml-auto rounded-md px-2 py-0.5 text-[10px] font-semibold ${engine.badge}`}>
                  {engine.text}
                </span>
              </div>
            </button>
          )
        })}
      </div>
    )
  }

  return (
    <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2 md:grid-cols-3 xl:grid-cols-5">
      {categories.map((category) => {
        const categoryTools = tools.filter((tool) => tool.categoryId === category.id)
        if (categoryTools.length === 0) return null
        const dotColor = CATEGORY_DOTS[category.id] || '#e04428'

        return (
          <section
            key={category.id}
            className="studio-card flex flex-col rounded-2xl p-2.5"
          >
            <div className="mb-2 flex items-center justify-between gap-2 px-2 pt-1 pb-1.5 border-b border-[var(--border-subtle)]">
              <div className="flex min-w-0 items-center gap-2">
                <span
                  className="h-2 w-2 shrink-0 rounded-full"
                  style={{ backgroundColor: dotColor }}
                />
                <h3 className="truncate text-[10px] font-bold tracking-wider text-[var(--text-muted)]">
                  {category.title}
                </h3>
              </div>
              <span className="rounded bg-[var(--bg-chip)] px-1.5 py-0.5 text-[9.5px] font-semibold tabular-nums text-[var(--text-muted)]">
                {categoryTools.length}
              </span>
            </div>

            <div className="space-y-0.5">
              {categoryTools.map((tool) => {
                const missingRequired =
                  tool.requiresTool &&
                  health &&
                  !externalTools[tool.requiresTool]?.available
                const isHighlighted = highlightedIds?.has(tool.id)
                return (
                  <button
                    key={tool.id}
                    type="button"
                    onClick={() => onSelectTool(tool)}
                    onMouseEnter={() => onHoverTool?.(tool)}
                    onMouseLeave={() => onHoverTool?.(null)}
                    onFocus={() => onHoverTool?.(tool)}
                    onBlur={() => onHoverTool?.(null)}
                    className={`group flex w-full items-center gap-2.5 rounded-xl px-2 py-1.5 text-left transition duration-150 active:scale-[0.99] ${
                      isHighlighted
                        ? 'bg-[var(--accent-soft)] ring-1 ring-[var(--accent-border)]'
                        : 'hover:bg-[var(--bg-chip)]'
                    }`}
                  >
                    <ToolIcon tool={tool} />
                    <span className="min-w-0 flex-1 truncate text-[12.5px] font-medium text-[var(--text-primary)]">
                      {tool.title}
                    </span>
                    {missingRequired ? (
                      <span
                        className="h-1.5 w-1.5 shrink-0 rounded-full"
                        style={{ backgroundColor: 'var(--warn-dot)' }}
                      />
                    ) : (
                      <ChevronRight className="h-3.5 w-3.5 shrink-0 text-[var(--text-muted)] opacity-0 transition group-hover:translate-x-0.5 group-hover:opacity-100" />
                    )}
                  </button>
                )
              })}
            </div>
          </section>
        )
      })}
    </div>
  )
}
