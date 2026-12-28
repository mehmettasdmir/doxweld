import { AlertTriangle, X } from 'lucide-react'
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
    <div className="studio-badge-warn flex w-full items-start justify-between gap-3 rounded-xl px-4 py-3 text-xs">
      <div className="flex items-start gap-2.5">
        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
        <div className="space-y-1">
          <p className="font-semibold">{t('banner.title')}</p>
          <ul className="list-disc space-y-0.5 pl-4 opacity-90">
            {warnings.map((warning) => (
              <li key={warning}>{warning}</li>
            ))}
          </ul>
        </div>
      </div>
      <button
        type="button"
        onClick={() => setDismissed(true)}
        className="flex min-h-7 min-w-7 shrink-0 items-center justify-center rounded-md p-1 opacity-75 transition hover:opacity-100"
        aria-label={t('banner.dismiss')}
      >
        <X className="h-3.5 w-3.5" />
      </button>
    </div>
  )
}
