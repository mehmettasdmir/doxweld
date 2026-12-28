import { useI18n } from '../i18n/I18nContext'

export default function GlobalDropOverlay({ visible }) {
  const { t } = useI18n()
  if (!visible) return null

  return (
    <div
      className="pointer-events-none fixed inset-0 z-50 flex items-center justify-center p-8"
      style={{ backgroundColor: 'var(--backdrop-modal)' }}
    >
      <div className="w-full max-w-md rounded-[4px] border border-dashed border-[var(--accent)] bg-[var(--bg-canvas)] px-8 py-8 text-center">
        <h3 className="text-[18px] font-semibold text-[var(--text-primary)]">
          {t('overlay.title')}
        </h3>
        <p className="mt-1 text-[14px] text-[var(--text-secondary)]">
          {t('overlay.subtitle')}
        </p>
      </div>
    </div>
  )
}
