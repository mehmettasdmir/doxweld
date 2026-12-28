import { Clock, Info, Trash2 } from 'lucide-react'
import { useI18n } from '../i18n/I18nContext'
import ToolIcon from './ToolIcon'

function getShortVersion(rawVersion) {
  if (!rawVersion) return ''
  const match = rawVersion.match(/\d+\.\d+(\.\d+)?(\.\d+)?/)
  return match ? `v${match[0]}` : ''
}

function getEngineLabel(tool, externalTools, t) {
  if (tool.requiresTool === 'libreoffice') {
    const lo = externalTools.libreoffice
    return lo?.available
      ? { text: `${t('engines.libreoffice')} ${getShortVersion(lo.version)}`.trim(), cls: 'studio-badge-ok' }
      : { text: t('engines.libreofficeRequired'), cls: 'studio-badge-warn' }
  }
  if (tool.requiresTool === 'ghostscript') {
    const gs = externalTools.ghostscript
    return gs?.available
      ? { text: `${t('engines.ghostscript')} ${getShortVersion(gs.version)}`.trim(), cls: 'studio-badge-ok' }
      : { text: t('engines.ghostscriptRequired'), cls: 'studio-badge-warn' }
  }
  if (tool.optionalTool === 'ghostscript' && externalTools.ghostscript?.available) {
    const version = getShortVersion(externalTools.ghostscript.version)
    return {
      text: version ? t('engines.ghostscriptPlusPython', { version }) : t('engines.ghostscript'),
      cls: 'studio-badge-ok',
    }
  }
  if (tool.optionalTool === 'office') {
    if (externalTools.libreoffice?.available) {
      return {
        text: `${t('engines.libreoffice')} ${getShortVersion(externalTools.libreoffice.version)}`.trim(),
        cls: 'studio-badge-ok',
      }
    }
    if (externalTools.ms_office?.available) {
      return {
        text: `${t('engines.msOffice')} (${externalTools.ms_office.version || ''})`.replace(' ()', ''),
        cls: 'studio-badge-ok',
      }
    }
    return { text: t('engines.offlinePython'), cls: 'studio-badge-info' }
  }
  if (tool.optionalTool === 'libreoffice') {
    return externalTools.libreoffice?.available
      ? { text: t('engines.dxfAndDwgReady'), cls: 'studio-badge-ok' }
      : { text: t('engines.dxfOfflineDwgOptional'), cls: 'studio-badge-info' }
  }
  return { text: t('engines.offlinePython'), cls: 'studio-badge-info' }
}

function formatFormatList(accept) {
  if (!accept) return []
  return accept
    .split(',')
    .map((part) => part.trim().toLowerCase())
    .filter(Boolean)
    .slice(0, 10)
}

function getCategoryTitle(categories, categoryId) {
  return categories.find((item) => item.id === categoryId)?.title || ''
}

export default function StudioBottomDeck({
  categories,
  tools,
  health,
  hoveredTool,
  recentJobs,
  onSelectToolById,
  onClearRecent,
}) {
  const { t, formatTime } = useI18n()
  const externalTools = health?.external_tools || {}
  const hoveredEngine = hoveredTool ? getEngineLabel(hoveredTool, externalTools, t) : null

  return (
    <section className="grid grid-cols-1 gap-3.5 xl:grid-cols-12">
      <div className="studio-card flex min-h-[126px] flex-col justify-between rounded-2xl p-4 xl:col-span-7">
        {hoveredTool ? (
          <div className="flex h-full flex-col justify-between gap-3">
            <div className="flex items-start gap-3.5">
              <ToolIcon tool={hoveredTool} size="lg" />
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded-md bg-[var(--bg-chip)] px-2 py-0.5 text-[10px] font-bold tracking-wider text-[var(--text-muted)]">
                    {getCategoryTitle(categories, hoveredTool.categoryId)}
                  </span>
                  <span className={`rounded-md px-2 py-0.5 text-[10px] font-semibold ${hoveredEngine.cls}`}>
                    {hoveredEngine.text}
                  </span>
                </div>
                <h3 className="mt-1.5 text-sm font-bold text-[var(--text-primary)]">
                  {hoveredTool.title}
                </h3>
                <p className="mt-1 text-xs leading-relaxed text-[var(--text-secondary)]">
                  {hoveredTool.description}
                </p>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-1.5 border-t border-[var(--border-subtle)] pt-2.5">
              <span className="mr-1 text-[10px] font-bold uppercase tracking-wider text-[var(--text-muted)]">
                {t('deck.supported')}
              </span>
              {formatFormatList(hoveredTool.accept).map((ext) => (
                <span
                  key={ext}
                  className="rounded-md bg-[var(--bg-chip)] px-1.5 py-0.5 text-[10px] font-medium text-[var(--text-secondary)]"
                >
                  {ext}
                </span>
              ))}
            </div>
          </div>
        ) : (
          <div className="flex h-full items-center gap-3.5 px-1">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[var(--bg-chip)] text-[var(--text-muted)]">
              <Info className="h-5 w-5" />
            </div>
            <div className="min-w-0">
              <h3 className="text-xs font-bold text-[var(--text-primary)]">
                {t('deck.inspectorTitle')}
              </h3>
              <p className="mt-1 max-w-[65ch] text-xs leading-relaxed text-[var(--text-muted)]">
                {t('deck.inspectorIdle')}
              </p>
            </div>
          </div>
        )}
      </div>

      <div className="studio-card flex min-h-[126px] flex-col rounded-2xl p-4 xl:col-span-5">
        <div className="mb-2 flex items-center justify-between">
          <div className="flex items-center gap-2 text-xs font-bold text-[var(--text-primary)]">
            <Clock className="h-4 w-4 text-[var(--text-muted)]" />
            <span>{t('deck.recentTitle')}</span>
          </div>
          {recentJobs.length > 0 && (
            <button
              type="button"
              onClick={onClearRecent}
              className="inline-flex min-h-7 items-center gap-1 rounded-md px-2 py-1 text-[11px] font-medium text-[var(--text-muted)] transition hover:bg-[var(--bg-chip)] hover:text-[var(--text-primary)]"
            >
              <Trash2 className="h-3 w-3" />
              {t('deck.clear')}
            </button>
          )}
        </div>

        {recentJobs.length > 0 ? (
          <ul className="max-h-48 space-y-1 overflow-y-auto pr-1">
            {recentJobs.map((job, idx) => {
              const toolRef = tools.find((item) => item.id === job.toolId)
              return (
                <li key={`${job.toolId}-${job.timestamp}-${idx}`}>
                  <button
                    type="button"
                    onClick={() => onSelectToolById(job.toolId)}
                    className="flex w-full items-center gap-2.5 rounded-xl px-2 py-1.5 text-left transition hover:bg-[var(--bg-chip)]"
                  >
                    {toolRef && <ToolIcon tool={toolRef} size="sm" />}
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-xs font-medium text-[var(--text-primary)]">
                        {job.filename}
                      </p>
                      <p className="truncate text-[11px] text-[var(--text-muted)]">
                        {toolRef?.title || job.toolTitle}
                        {job.sizeSummary ? ` · ${job.sizeSummary}` : ''}
                      </p>
                    </div>
                    <span className="shrink-0 tabular-nums text-[10px] text-[var(--text-muted)]">
                      {formatTime(job.timestamp)}
                    </span>
                  </button>
                </li>
              )
            })}
          </ul>
        ) : (
          <div className="flex flex-1 items-center">
            <p className="max-w-[56ch] text-xs leading-relaxed text-[var(--text-muted)]">
              {t('deck.recentEmpty')}
            </p>
          </div>
        )}
      </div>
    </section>
  )
}
