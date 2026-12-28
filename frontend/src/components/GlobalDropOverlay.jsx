import { UploadCloud } from 'lucide-react'
import { useI18n } from '../i18n/I18nContext'

export default function GlobalDropOverlay({ visible }) {
  const { t } = useI18n()
  if (!visible) return null

  return (
    <div
      className="pointer-events-none fixed inset-0 z-50 flex items-center justify-center p-8 backdrop-blur-sm"
      style={{ backgroundColor: 'var(--backdrop-modal)' }}
    >
      <div
        className="studio-modal flex w-full max-w-lg flex-col items-center justify-center rounded-3xl border-2 border-dashed px-10 py-14 text-center"
        style={{ borderColor: 'var(--accent)' }}
      >
        <div className="studio-badge-accent mb-4 flex h-16 w-16 items-center justify-center rounded-2xl">
          <UploadCloud className="h-9 w-9" />
        </div>
        <h3 className="text-lg font-bold text-[var(--text-primary)]">{t('overlay.title')}</h3>
        <p className="mt-1.5 text-xs text-[var(--text-secondary)]">{t('overlay.subtitle')}</p>
      </div>
    </div>
  )
}
