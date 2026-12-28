import {
  AlertTriangle,
  ArrowUpCircle,
  CheckCircle2,
  Download,
  ExternalLink,
  Loader2,
  RefreshCw,
  ShieldCheck,
  X,
} from 'lucide-react'
import { useEffect, useId, useRef, useState } from 'react'
import {
  checkForUpdates,
  fetchUpdateConfig,
  fetchUpdateStatus,
  installDownloadedUpdate,
  startUpdateDownload,
} from '../api/client'
import { useI18n } from '../i18n/I18nContext'

function formatBytes(bytes) {
  if (!Number.isFinite(bytes) || bytes <= 0) return '0 MB'
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export default function UpdateModal({
  open,
  onClose,
  currentVersion,
  autoCheckEnabled,
  onToggleAutoCheck,
  initialInfo,
  onUpdateInfo,
}) {
  const { t } = useI18n()
  const titleId = useId()
  const descId = useId()
  const dialogRef = useRef(null)
  const prevFocusRef = useRef(null)

  const [config, setConfig] = useState(null)
  const [info, setInfo] = useState(initialInfo || null)
  const [checking, setChecking] = useState(false)
  const [checkError, setCheckError] = useState('')
  const [downloadState, setDownloadState] = useState({ status: 'idle', percent: 0 })
  const [installing, setInstalling] = useState(false)

  useEffect(() => {
    setInfo(initialInfo || null)
  }, [initialInfo])

  useEffect(() => {
    if (!open) return undefined
    prevFocusRef.current = document.activeElement
    const prevOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    dialogRef.current?.focus()

    let cancelled = false
    fetchUpdateConfig()
      .then((data) => {
        if (!cancelled) setConfig(data)
      })
      .catch(() => {})
    fetchUpdateStatus()
      .then((data) => {
        if (!cancelled && data?.status) setDownloadState(data)
      })
      .catch(() => {})

    function onKeyDown(event) {
      if (event.key === 'Escape') {
        event.preventDefault()
        onClose()
        return
      }
      if (event.key === 'Tab' && dialogRef.current) {
        const focusables = dialogRef.current.querySelectorAll(
          'button:not([disabled]), a[href], input:not([disabled]), [tabindex]:not([tabindex="-1"])',
        )
        if (focusables.length === 0) return
        const first = focusables[0]
        const last = focusables[focusables.length - 1]
        if (event.shiftKey && document.activeElement === first) {
          event.preventDefault()
          last.focus()
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault()
          first.focus()
        }
      }
    }

    window.addEventListener('keydown', onKeyDown)
    return () => {
      cancelled = true
      document.body.style.overflow = prevOverflow
      window.removeEventListener('keydown', onKeyDown)
      if (prevFocusRef.current && typeof prevFocusRef.current.focus === 'function') {
        prevFocusRef.current.focus()
      }
    }
  }, [open, onClose])

  useEffect(() => {
    if (!open) return undefined
    if (downloadState.status !== 'downloading' && downloadState.status !== 'verifying') {
      return undefined
    }
    const timer = setInterval(async () => {
      try {
        const next = await fetchUpdateStatus()
        setDownloadState(next)
      } catch {
      }
    }, 400)
    return () => clearInterval(timer)
  }, [open, downloadState.status])

  if (!open) return null

  async function handleCheck() {
    setChecking(true)
    setCheckError('')
    try {
      const data = await checkForUpdates()
      setInfo(data)
      onUpdateInfo?.(data)
    } catch (err) {
      setCheckError(err.message || t('updater.checkFailed'))
    } finally {
      setChecking(false)
    }
  }

  async function handleDownload() {
    if (!info?.installer_url || !info?.checksums_url || !info?.installer_name) return
    setCheckError('')
    try {
      const next = await startUpdateDownload({
        installer_url: info.installer_url,
        installer_name: info.installer_name,
        checksums_url: info.checksums_url,
        version: info.latest_version || '',
      })
      setDownloadState(next)
    } catch (err) {
      setCheckError(err.message || t('updater.downloadFailed'))
    }
  }

  async function handleInstall() {
    setInstalling(true)
    setCheckError('')
    try {
      await installDownloadedUpdate()
    } catch (err) {
      setCheckError(err.message || t('updater.installFailed'))
      setInstalling(false)
    }
  }

  const versionLabel = config?.current_version || currentVersion || '1.0.0'
  const repoLabel = info?.repo || config?.repo || ''
  const unconfigured = info ? !info.configured : config ? !config.configured : false
  const isBusy = downloadState.status === 'downloading' || downloadState.status === 'verifying'
  const isReady = downloadState.status === 'ready'

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 backdrop-blur-sm"
      style={{ backgroundColor: 'var(--backdrop-modal)' }}
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose()
      }}
    >
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        aria-describedby={descId}
        tabIndex={-1}
        className="studio-modal flex max-h-[88vh] w-full max-w-lg flex-col overflow-hidden rounded-2xl"
      >
        <div className="flex items-start justify-between gap-3 border-b border-[var(--border-subtle)] px-5 py-4">
          <div className="flex min-w-0 items-center gap-3">
            <div className="studio-badge-accent flex h-10 w-10 shrink-0 items-center justify-center rounded-xl">
              <ArrowUpCircle className="h-5 w-5" />
            </div>
            <div className="min-w-0">
              <h2 id={titleId} className="truncate text-base font-bold text-[var(--text-primary)]">
                {t('updater.title')}
              </h2>
              <p id={descId} className="text-xs text-[var(--text-muted)]">
                {t('updater.currentVersion', { version: versionLabel })}
                {repoLabel ? ` · ${repoLabel}` : ''}
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label={t('updater.close')}
            className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-chip)] text-[var(--text-muted)] transition hover:bg-[var(--bg-chip-hover)] hover:text-[var(--text-primary)]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="space-y-4 overflow-y-auto px-5 py-4">
          <div className="studio-badge-ok flex items-start gap-2.5 rounded-xl px-3.5 py-2.5 text-xs">
            <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{t('updater.privacyNote')}</span>
          </div>

          <label className="flex cursor-pointer items-center justify-between gap-3 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] px-3.5 py-3 text-xs">
            <div className="min-w-0">
              <p className="font-semibold text-[var(--text-primary)]">{t('updater.autoCheckLabel')}</p>
              <p className="mt-0.5 text-[11px] text-[var(--text-muted)]">{t('updater.autoCheckHint')}</p>
            </div>
            <input
              type="checkbox"
              checked={Boolean(autoCheckEnabled)}
              onChange={(event) => onToggleAutoCheck(event.target.checked)}
              className="h-4 w-4 shrink-0"
              style={{ accentColor: 'var(--accent)' }}
            />
          </label>

          {unconfigured && (
            <div className="studio-badge-warn rounded-xl px-3.5 py-3 text-xs">
              {t('updater.notConfigured')}
            </div>
          )}

          {checkError && (
            <div role="alert" className="studio-badge-err flex items-start gap-2 rounded-xl px-3.5 py-3 text-xs">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{checkError}</span>
            </div>
          )}

          {downloadState.status === 'error' && downloadState.error && (
            <div role="alert" className="studio-badge-err flex items-start gap-2 rounded-xl px-3.5 py-3 text-xs">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{downloadState.error}</span>
            </div>
          )}

          {info?.configured && !info.update_available && (
            <div className="studio-badge-ok flex items-center gap-2.5 rounded-xl px-3.5 py-3 text-xs">
              <CheckCircle2 className="h-4 w-4 shrink-0" />
              <span>{t('updater.upToDate', { version: info.latest_version || versionLabel })}</span>
            </div>
          )}

          {info?.configured && info.update_available && (
            <div className="studio-badge-accent space-y-3 rounded-xl p-3.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="text-sm font-bold text-[var(--text-primary)]">
                    {t('updater.newVersionTitle', { version: info.latest_version })}
                  </p>
                  {info.installer_size > 0 && (
                    <p className="text-[11px] opacity-85">
                      {info.installer_name} · {formatBytes(info.installer_size)}
                    </p>
                  )}
                </div>
                {info.release_url && (
                  <a
                    href={info.release_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 rounded-lg border border-[var(--border-strong)] bg-[var(--bg-elevated)] px-2.5 py-1.5 text-[11px] font-medium text-[var(--text-primary)] transition hover:bg-[var(--bg-hover)]"
                  >
                    <ExternalLink className="h-3.5 w-3.5" />
                    {t('updater.viewRelease')}
                  </a>
                )}
              </div>

              {info.release_notes && (
                <div className="max-h-36 overflow-y-auto whitespace-pre-wrap rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-input)] p-2.5 text-[11px] leading-relaxed text-[var(--text-secondary)]">
                  {info.release_notes}
                </div>
              )}

              {isBusy && (
                <div className="space-y-1.5">
                  <div className="flex items-center justify-between text-[11px] text-[var(--text-primary)]">
                    <span>
                      {downloadState.status === 'verifying'
                        ? t('updater.verifying')
                        : t('updater.downloading', {
                            downloaded: formatBytes(downloadState.downloaded_bytes),
                            total: formatBytes(downloadState.total_bytes),
                          })}
                    </span>
                    <span className="tabular-nums font-semibold">{downloadState.percent || 0}%</span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-[var(--bg-chip)]">
                    <div
                      className="h-full rounded-full transition-all duration-300"
                      style={{
                        width: `${Math.max(4, downloadState.percent || 0)}%`,
                        backgroundColor: 'var(--accent)',
                      }}
                    />
                  </div>
                </div>
              )}

              {isReady && (
                <div className="studio-badge-ok rounded-lg px-3 py-2 text-[11px]">
                  <p className="flex items-center gap-1.5 font-semibold">
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    {t('updater.verifiedReady')}
                  </p>
                  {downloadState.actual_sha256 && (
                    <p className="mt-1 truncate font-mono text-[10px] opacity-90">
                      SHA-256: {downloadState.actual_sha256}
                    </p>
                  )}
                </div>
              )}

              {!info.can_auto_install && !isReady && (
                <p className="text-[11px] text-[var(--text-secondary)]">{t('updater.manualDownloadHint')}</p>
              )}
            </div>
          )}
        </div>

        <div className="flex flex-wrap items-center justify-end gap-2 border-t border-[var(--border-subtle)] px-5 py-3.5">
          <button
            type="button"
            onClick={handleCheck}
            disabled={checking || isBusy || installing}
            className="inline-flex items-center gap-2 rounded-xl border border-[var(--border-strong)] bg-[var(--bg-chip)] px-3.5 py-2 text-xs font-medium text-[var(--text-primary)] transition hover:bg-[var(--bg-chip-hover)] disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${checking ? 'animate-spin' : ''}`} />
            {checking ? t('updater.checking') : t('updater.checkNow')}
          </button>

          {info?.update_available && info.can_auto_install && !isReady && (
            <button
              type="button"
              onClick={handleDownload}
              disabled={isBusy}
              className="inline-flex items-center gap-2 rounded-xl bg-[var(--accent)] px-4 py-2 text-xs font-semibold text-white transition hover:bg-[var(--accent-hover)] disabled:opacity-50"
            >
              {isBusy ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Download className="h-3.5 w-3.5" />}
              {isBusy ? t('updater.downloadingShort') : t('updater.downloadAndVerify')}
            </button>
          )}

          {isReady && (
            <button
              type="button"
              onClick={handleInstall}
              disabled={installing}
              className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-emerald-500 disabled:opacity-50"
            >
              {installing ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <ArrowUpCircle className="h-3.5 w-3.5" />
              )}
              {installing ? t('updater.launching') : t('updater.installAndRestart')}
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
