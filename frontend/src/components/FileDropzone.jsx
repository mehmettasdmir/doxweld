import { ArrowDown, ArrowUp, File, Trash2, UploadCloud } from 'lucide-react'
import { useEffect, useMemo, useRef, useState } from 'react'
import { useI18n } from '../i18n/I18nContext'

const MAX_UPLOAD_MB = 200
const MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024
const OFFICE_EXTS = new Set([
  '.doc', '.docx', '.dotx', '.rtf', '.txt', '.xls', '.xlsx', '.xlsm', '.csv',
  '.ppt', '.pptx', '.pps', '.ppsx', '.odt', '.ods', '.odp', '.odg', '.odf',
  '.pub', '.pages', '.numbers', '.key',
])
const IMAGE_EXTS = new Set(['.png', '.jpg', '.jpeg', '.webp', '.bmp', '.tiff', '.tif', '.gif'])

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

function getExtension(filename) {
  const idx = filename.lastIndexOf('.')
  return idx >= 0 ? filename.slice(idx).toLowerCase() : ''
}

export default function FileDropzone({ accept, multiple, files, onChange, disabled = false }) {
  const { t } = useI18n()
  const inputRef = useRef(null)
  const idMapRef = useRef(new WeakMap())
  const counterRef = useRef(1)
  const [dragging, setDragging] = useState(false)
  const [rejectedMessage, setRejectedMessage] = useState('')
  const [showAllFormats, setShowAllFormats] = useState(false)

  useEffect(() => {
    const clearDrag = () => setDragging(false)
    window.addEventListener('blur', clearDrag)
    return () => window.removeEventListener('blur', clearDrag)
  }, [])

  const extensionList = useMemo(() => {
    if (!accept) return []
    return accept
      .split(',')
      .map((part) => part.trim().toLowerCase())
      .filter((part) => part.startsWith('.'))
  }, [accept])

  const allowedExtensions = useMemo(
    () => (extensionList.length > 0 ? new Set(extensionList) : null),
    [extensionList],
  )

  const formatSummary = useMemo(() => {
    if (extensionList.length === 0) return t('dropzone.allFiles')
    if (extensionList.length <= 8) return extensionList.join(', ')
    const groups = []
    if (extensionList.includes('.pdf')) groups.push(t('dropzone.formatGroups.pdf'))
    if (extensionList.some((ext) => OFFICE_EXTS.has(ext))) groups.push(t('dropzone.formatGroups.office'))
    if (extensionList.some((ext) => IMAGE_EXTS.has(ext))) groups.push(t('dropzone.formatGroups.image'))
    if (extensionList.some((ext) => ext !== '.pdf' && !OFFICE_EXTS.has(ext) && !IMAGE_EXTS.has(ext))) {
      groups.push(t('dropzone.formatGroups.other'))
    }
    return groups.join(', ')
  }, [extensionList, t])

  const totalBytes = useMemo(
    () => files.reduce((sum, file) => sum + (file.size || 0), 0),
    [files],
  )

  function getStableKey(file) {
    let key = idMapRef.current.get(file)
    if (!key) {
      key = counterRef.current++
      idMapRef.current.set(file, key)
    }
    return key
  }

  function addFiles(fileList) {
    if (disabled) return
    const incoming = Array.from(fileList || [])
    if (incoming.length === 0) return

    const valid = []
    const rejectedFormat = []
    const rejectedSize = []
    let runningTotal = multiple ? totalBytes : 0

    for (const file of incoming) {
      const ext = getExtension(file.name)
      const isAllowed = !allowedExtensions || allowedExtensions.has(ext)
      const isReadable = file.size > 0 || file.type !== '' || ext !== ''
      if (!isAllowed || !isReadable) {
        rejectedFormat.push(file.name)
        continue
      }
      if (file.size > MAX_UPLOAD_BYTES || runningTotal + file.size > MAX_UPLOAD_BYTES) {
        rejectedSize.push(`${file.name} (${formatBytes(file.size)})`)
        continue
      }
      runningTotal += file.size
      valid.push(file)
    }

    const messages = []
    if (rejectedFormat.length > 0) {
      messages.push(t('dropzone.rejectedFormat', { files: rejectedFormat.join(', ') }))
    }
    if (rejectedSize.length > 0) {
      messages.push(
        t('dropzone.rejectedSize', { max: MAX_UPLOAD_MB, files: rejectedSize.join(', ') }),
      )
    }
    setRejectedMessage(messages.join(' · '))

    if (valid.length === 0) return
    if (multiple) {
      onChange([...files, ...valid])
    } else {
      onChange([valid[0]])
    }
  }

  function removeAt(index) {
    if (disabled) return
    onChange(files.filter((_, i) => i !== index))
  }

  function move(index, delta) {
    if (disabled) return
    const target = index + delta
    if (target < 0 || target >= files.length) return
    const next = [...files]
    const [item] = next.splice(index, 1)
    next.splice(target, 0, item)
    onChange(next)
  }

  const isCompactSingle = !multiple && files.length === 1

  return (
    <div className="space-y-3">
      {isCompactSingle ? (
        <div
          onDragOver={(e) => {
            if (disabled) return
            e.preventDefault()
            e.stopPropagation()
            setDragging(true)
          }}
          onDragLeave={(e) => {
            if (!e.currentTarget.contains(e.relatedTarget)) {
              setDragging(false)
            }
          }}
          onDrop={(e) => {
            e.preventDefault()
            e.stopPropagation()
            setDragging(false)
            if (!disabled) addFiles(e.dataTransfer.files)
          }}
          className={`flex items-center justify-between gap-3 rounded-xl px-3.5 py-2.5 text-xs transition ${
            dragging ? 'studio-badge-accent' : 'studio-badge-ok'
          }`}
        >
          <div className="flex min-w-0 items-center gap-2.5">
            <File className="h-4 w-4 shrink-0" />
            <span className="truncate font-semibold text-[var(--text-primary)]">{files[0].name}</span>
            <span className="shrink-0 text-[11px] text-[var(--text-muted)]">
              {formatBytes(files[0].size)}
            </span>
          </div>
          <div className="flex shrink-0 items-center gap-1.5">
            <button
              type="button"
              disabled={disabled}
              onClick={() => {
                if (!disabled) inputRef.current?.click()
              }}
              className="rounded-lg border border-[var(--border-strong)] bg-[var(--bg-elevated)] px-2.5 py-1 text-[11px] font-medium text-[var(--text-primary)] transition hover:bg-[var(--bg-hover)] disabled:opacity-40"
            >
              {t('dropzone.changeFile')}
            </button>
            <button
              type="button"
              disabled={disabled}
              onClick={() => removeAt(0)}
              className="flex min-h-7 min-w-7 items-center justify-center rounded-lg p-1.5 text-[var(--text-muted)] transition hover:bg-[var(--err-bg)] hover:text-[var(--err-text)] disabled:opacity-30"
              title={t('dropzone.remove')}
              aria-label={t('dropzone.removeAria', { name: files[0].name })}
            >
              <Trash2 className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      ) : (
        <div
          role="button"
          tabIndex={disabled ? -1 : 0}
          aria-disabled={disabled}
          onClick={() => {
            if (!disabled) inputRef.current?.click()
          }}
          onKeyDown={(e) => {
            if (disabled) return
            if (e.key === 'Enter' || e.key === ' ') {
              e.preventDefault()
              inputRef.current?.click()
            }
          }}
          onDragOver={(e) => {
            if (disabled) return
            e.preventDefault()
            e.stopPropagation()
            setDragging(true)
          }}
          onDragLeave={(e) => {
            if (!e.currentTarget.contains(e.relatedTarget)) {
              setDragging(false)
            }
          }}
          onDrop={(e) => {
            e.preventDefault()
            e.stopPropagation()
            setDragging(false)
            if (!disabled) addFiles(e.dataTransfer.files)
          }}
          className={`flex flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-7 text-center transition ${
            disabled ? 'cursor-not-allowed opacity-50' : 'cursor-pointer'
          }`}
          style={{
            borderColor: dragging ? 'var(--focus-ring)' : 'var(--border-strong)',
            backgroundColor: dragging ? 'var(--accent-soft)' : 'var(--bg-surface)',
          }}
        >
          <UploadCloud
            className="mb-2 h-8 w-8"
            style={{ color: dragging ? 'var(--accent)' : 'var(--text-muted)' }}
          />
          <p className="text-sm font-semibold text-[var(--text-primary)]">
            {multiple ? t('dropzone.promptMultiple') : t('dropzone.promptSingle')}
          </p>
          <p className="mt-1 text-[11px] text-[var(--text-muted)]">
            {showAllFormats ? extensionList.join(', ') : formatSummary} ·{' '}
            {t('dropzone.maxLabel', { max: MAX_UPLOAD_MB })}
          </p>
          {extensionList.length > 8 && (
            <button
              type="button"
              disabled={disabled}
              onClick={(e) => {
                e.stopPropagation()
                setShowAllFormats((prev) => !prev)
              }}
              className="mt-1.5 rounded px-2 py-0.5 text-[11px] font-semibold transition hover:opacity-80"
              style={{ color: 'var(--accent-text)' }}
            >
              {showAllFormats
                ? t('dropzone.hideFormats')
                : t('dropzone.showAllFormats', { count: extensionList.length })}
            </button>
          )}
        </div>
      )}
      <input
        ref={inputRef}
        type="file"
        accept={accept}
        multiple={multiple}
        disabled={disabled}
        className="hidden"
        onChange={(e) => {
          addFiles(e.target.files)
          e.target.value = ''
        }}
      />

      {rejectedMessage && (
        <p role="alert" className="studio-badge-warn rounded-lg px-3 py-2 text-[11px]">
          {rejectedMessage}
        </p>
      )}

      {!isCompactSingle && files.length > 0 && (
        <div className="space-y-2">
          {multiple && (
            <div className="flex items-center justify-between px-1 text-[11px] text-[var(--text-muted)]">
              <span>
                {t('dropzone.totalCount', {
                  count: files.length,
                  size: formatBytes(totalBytes),
                  max: MAX_UPLOAD_MB,
                })}
              </span>
              <button
                type="button"
                disabled={disabled}
                onClick={() => {
                  setRejectedMessage('')
                  onChange([])
                }}
                className="rounded px-2 py-0.5 font-medium text-[var(--text-secondary)] transition hover:bg-[var(--bg-chip)] hover:text-[var(--text-primary)] disabled:opacity-40"
              >
                {t('dropzone.clearAll')}
              </button>
            </div>
          )}

          <ul className="max-h-44 space-y-1.5 overflow-y-auto pr-1">
            {files.map((file, index) => (
              <li
                key={getStableKey(file)}
                className="flex items-center justify-between gap-2 rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-surface)] px-3 py-2 text-xs"
              >
                <div className="flex min-w-0 items-center gap-2">
                  <File className="h-3.5 w-3.5 shrink-0 text-[var(--text-muted)]" />
                  <span className="truncate font-medium text-[var(--text-primary)]">{file.name}</span>
                  <span className="shrink-0 text-[11px] text-[var(--text-muted)]">
                    {formatBytes(file.size)}
                  </span>
                </div>
                <div className="flex shrink-0 items-center gap-1">
                  {multiple && files.length > 1 && (
                    <>
                      <button
                        type="button"
                        onClick={() => move(index, -1)}
                        disabled={disabled || index === 0}
                        className="flex min-h-7 min-w-7 items-center justify-center rounded p-1.5 text-[var(--text-muted)] hover:bg-[var(--bg-chip)] hover:text-[var(--text-primary)] disabled:opacity-30"
                        title={t('dropzone.moveUp')}
                        aria-label={t('dropzone.moveUpAria', { name: file.name })}
                      >
                        <ArrowUp className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => move(index, 1)}
                        disabled={disabled || index === files.length - 1}
                        className="flex min-h-7 min-w-7 items-center justify-center rounded p-1.5 text-[var(--text-muted)] hover:bg-[var(--bg-chip)] hover:text-[var(--text-primary)] disabled:opacity-30"
                        title={t('dropzone.moveDown')}
                        aria-label={t('dropzone.moveDownAria', { name: file.name })}
                      >
                        <ArrowDown className="h-3.5 w-3.5" />
                      </button>
                    </>
                  )}
                  <button
                    type="button"
                    disabled={disabled}
                    onClick={() => removeAt(index)}
                    className="flex min-h-7 min-w-7 items-center justify-center rounded p-1.5 text-[var(--text-muted)] hover:bg-[var(--err-bg)] hover:text-[var(--err-text)] disabled:opacity-30"
                    title={t('dropzone.remove')}
                    aria-label={t('dropzone.removeAria', { name: file.name })}
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}
