import {
  AlertTriangle,
  ArrowUpCircle,
  CheckCircle2,
  Download,
  ExternalLink,
  Loader2,
  RefreshCw,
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
    setCheckError('')
    setInstalling(false)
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
    let cancelled = false
    const timer = setInterval(async () => {
      try {
        const next = await fetchUpdateStatus()
        if (!cancelled) setDownloadState(next)
      } catch {
      }
    }, 400)
    return () => {
      cancelled = true
      clearInterval(timer)
    }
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
      const res = await installDownloadedUpdate()
      if (!res?.will_exit) {
        setInstalling(false)
      }
    } catch (err) {
      setCheckError(err.message || t('updater.installFailed'))
      setInstalling(false)
    }
  }

  const versionLabel = config?.current_version || currentVersion || '1.0.5'
  const repoLabel = info?.repo || config?.repo || ''
  const unconfigured = info ? !info.configured : config ? !config.configured : false
  const isBusy = downloadState.status === 'downloading' || downloadState.status === 'verifying'
  const isReady = downloadState.status === 'ready'

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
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
        className="studio-modal flex max-h-[88vh] w-full max-w-lg flex-col overflow-hidden rounded-[4px]"
      >
        <div className="flex shrink-0 items-start justify-between gap-3 border-b border-[var(--border)] px-4 py-3">
          <div className="min-w-0">
            <h2 id={titleId} className="truncate text-[18px] font-semibold text-[var(--text-primary)]">
              {t('updater.title')}
            </h2>
            <p id={descId} className="mt-0.5 text-[13px] text-[var(--text-secondary)]">
              {t('updater.currentVersion', { version: versionLabel })}
              {repoLabel ? ` · ${repoLabel}` : ''}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label={t('updater.close')}
            className="flex h-8 w-8 shrink-0 items-center justify-center rounded-[4px] border border-[var(--border)] bg-[var(--bg-panel)] text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="space-y-4 overflow-y-auto overflow-x-hidden p-4">
          <div className="rounded-[4px] border border-[var(--border)] bg-[var(--bg-panel)] px-3 py-2 text-[13px] text-[var(--text-secondary)]">
            {t('updater.privacyNote')}
          </div>

          <label className="flex cursor-pointer items-center justify-between gap-3 rounded-[4px] border border-[var(--border)] bg-[var(--bg-panel)] px-3 py-2.5 text-[14px]">
            <div className="min-w-0">
              <p className="font-medium text-[var(--text-primary)]">{t('updater.autoCheckLabel')}</p>
              <p className="mt-0.5 text-[12px] text-[var(--text-muted)]">{t('updater.autoCheckHint')}</p>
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
            <div className="studio-badge-warn rounded-[4px] px-3 py-2 text-[13px]">
              {t('updater.notConfigured')}
            </div>
          )}

          {checkError && (
            <div role="alert" className="studio-badge-err flex items-start gap-2 rounded-[4px] px-3 py-2 text-[13px] break-words [overflow-wrap:anywhere]">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
              <span className="min-w-0">{checkError}</span>
            </div>
          )}

          {downloadState.status === 'error' && downloadState.error && (
            <div role="alert" className="studio-badge-err flex items-start gap-2 rounded-[4px] px-3 py-2 text-[13px] break-words [overflow-wrap:anywhere]">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
              <span className="min-w-0">{downloadState.error}</span>
            </div>
          )}

          {info?.configured && !info.update_available && (
            <div className="studio-badge-ok flex items-center gap-2 rounded-[4px] px-3 py-2 text-[13px]">
              <CheckCircle2 className="h-4 w-4 shrink-0" />
              <span>{t('updater.upToDate', { version: info.latest_version || versionLabel })}</span>
            </div>
          )}

          {info?.configured && info.update_available && (
            <div className="space-y-3 rounded-[4px] border border-[var(--border)] bg-[var(--bg-panel)] p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="text-[14px] font-semibold text-[var(--text-primary)]">
                    {t('updater.newVersionTitle', { version: info.latest_version })}
                  </p>
                  {info.installer_size > 0 && (
                    <p className="text-[12px] text-[var(--text-secondary)]">
                      {info.installer_name} · {formatBytes(info.installer_size)}
                    </p>
                  )}
                </div>
                {typeof info.release_url === 'string' && info.release_url.startsWith('https://github.com/') && (
                  <a
                    href={info.release_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex h-7 items-center gap-1 rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] px-2.5 text-[12px] font-medium text-[var(--text-primary)] hover:bg-[var(--bg-hover)]"
                  >
                    <ExternalLink className="h-3.5 w-3.5" />
                    {t('updater.viewRelease')}
                  </a>
                )}
              </div>

              {info.release_notes && (
                <div className="max-h-36 overflow-y-auto whitespace-pre-wrap rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] p-2.5 text-[12px] leading-relaxed text-[var(--text-secondary)]">
                  {info.release_notes}
                </div>
              )}

              {isBusy && (
                <div className="space-y-1.5">
                  <div className="flex items-center justify-between text-[12px] text-[var(--text-primary)]">
                    <span>
                      {downloadState.status === 'verifying'
                        ? t('updater.verifying')
                        : t('updater.downloading', {
                            downloaded: formatBytes(downloadState.downloaded_bytes),
                            total: formatBytes(downloadState.total_bytes),
                          })}
                    </span>
                    <span className="tabular-nums font-medium">{downloadState.percent || 0}%</span>
                  </div>
                  <div className="h-1.5 w-full overflow-hidden rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)]">
                    <div
                      className="h-full bg-[var(--text-primary)]"
                      style={{
                        width: `${Math.max(4, downloadState.percent || 0)}%`,
                      }}
                    />
                  </div>
                </div>
              )}

              {isReady && (
                <div className="studio-badge-ok rounded-[4px] px-3 py-2 text-[12px]">
                  <p className="flex items-center gap-1.5 font-medium">
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    {t('updater.verifiedReady')}
                  </p>
                  {downloadState.actual_sha256 && (
                    <p className="mt-1 truncate font-mono text-[11px] opacity-90">
                      SHA-256: {downloadState.actual_sha256}
                    </p>
                  )}
                </div>
              )}

              {!info.can_auto_install && !isReady && (
                <p className="text-[12px] text-[var(--text-secondary)]">{t('updater.manualDownloadHint')}</p>
              )}
            </div>
          )}
        </div>

        <div className="flex flex-wrap items-center justify-end gap-2 border-t border-[var(--border)] bg-[var(--bg-panel)] px-4 py-3">
          <button
            type="button"
            onClick={handleCheck}
            disabled={checking || isBusy || installing}
            className="inline-flex h-8 items-center gap-2 rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] px-3 text-[14px] font-medium text-[var(--text-primary)] hover:bg-[var(--bg-hover)] disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${checking ? 'animate-spin' : ''}`} />
            {checking ? t('updater.checking') : t('updater.checkNow')}
          </button>

          {info?.update_available && info.can_auto_install && !isReady && (
            <button
              type="button"
              onClick={handleDownload}
              disabled={isBusy}
              className="inline-flex h-8 items-center gap-2 rounded-[4px] bg-[var(--accent)] px-4 text-[14px] font-medium text-[var(--accent-fg)] hover:bg-[var(--accent-hover)] disabled:opacity-50"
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
              className="inline-flex h-8 items-center gap-2 rounded-[4px] bg-[var(--accent)] px-4 text-[14px] font-medium text-[var(--accent-fg)] hover:bg-[var(--accent-hover)] disabled:opacity-50"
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
