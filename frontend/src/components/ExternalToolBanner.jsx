import { X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useI18n } from '../i18n/I18nContext'

export default function ExternalToolBanner({ health, refreshKey = 0 }) {
  const { t } = useI18n()
  const [dismissed, setDismissed] = useState(false)
  const externalTools = health?.external_tools
  const warnings = []

  if (externalTools) {
    if (!externalTools.libreoffice?.available) {
      warnings.push(t('banner.libreofficeWarning'))
    }
    if (!externalTools.ghostscript?.available) {
      warnings.push(t('banner.ghostscriptWarning'))
    }
  }

  const warningsKey = warnings.join('|')

  useEffect(() => {
    setDismissed(false)
  }, [warningsKey, refreshKey])

  if (warnings.length === 0 || dismissed) {
    return null
  }

  return (
    <div className="flex w-full items-start justify-between gap-3 rounded-[4px] border border-[var(--border)] bg-[var(--bg-panel)] px-3 py-2 text-[13px] text-[var(--text-secondary)]">
      <div className="min-w-0 space-y-1">
        <p className="font-medium text-[var(--text-primary)]">{t('banner.title')}</p>
        <ul className="list-disc space-y-0.5 pl-4">
          {warnings.map((warning) => (
            <li key={warning}>{warning}</li>
          ))}
        </ul>
      </div>
      <button
        type="button"
        onClick={() => setDismissed(true)}
        className="flex h-6 w-6 shrink-0 items-center justify-center rounded-[4px] text-[var(--text-muted)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]"
        aria-label={t('banner.dismiss')}
      >
        <X className="h-3.5 w-3.5" />
      </button>
    </div>
  )
}
