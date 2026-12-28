import { useI18n } from '../i18n/I18nContext'
import ToolIcon from './ToolIcon'

export default function StudioBottomDeck({
  tools,
  recentJobs,
  onSelectToolById,
  onClearRecent,
}) {
  const { t, formatTime } = useI18n()

  if (!recentJobs || recentJobs.length === 0) {
    return null
  }

  return (
    <section className="mt-4 border-t border-[var(--border)] pt-4">
      <div className="mb-2 flex items-center justify-between px-2">
        <h3 className="text-[13px] font-semibold text-[var(--text-secondary)]">
          {t('deck.recentTitle')}
        </h3>
        <button
          type="button"
          onClick={onClearRecent}
          className="rounded-[4px] px-2 py-1 text-[12px] text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]"
        >
          {t('deck.clear')}
        </button>
      </div>

      <div>
        {recentJobs.map((job, idx) => {
          const toolRef = tools.find((item) => item.id === job.toolId)
          return (
            <button
              key={`${job.toolId}-${job.timestamp}-${idx}`}
              type="button"
              onClick={() => onSelectToolById(job.toolId)}
              className="grid w-full grid-cols-[24px_1fr_auto] items-center gap-3 rounded-[4px] border-b border-[var(--border)] px-2 py-1.5 text-left last:border-b-0 hover:bg-[var(--bg-hover)]"
            >
              {toolRef ? <ToolIcon tool={toolRef} size="xs" /> : <span className="h-6 w-6" />}
              <span className="min-w-0 truncate text-[14px] text-[var(--text-primary)]">
                <span className="font-medium">{job.filename}</span>
                <span className="ml-2 text-[13px] text-[var(--text-secondary)]">
                  {toolRef?.title || job.toolTitle}
                  {job.sizeSummary ? ` · ${job.sizeSummary}` : ''}
                </span>
              </span>
              <span className="shrink-0 text-[12px] tabular-nums text-[var(--text-muted)]">
                {formatTime(job.timestamp)}
              </span>
            </button>
          )
        })}
      </div>
    </section>
  )
}
