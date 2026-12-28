import { ChevronLeft, ChevronRight, Eraser, Loader2, PenTool, Upload } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { fetchPdfPagePreview } from '../api/client'
import { useI18n } from '../i18n/I18nContext'

const INK_COLORS = ['#0f172a', '#1d4ed8', '#b91c1c']

export default function VisualSignCanvas({
  file,
  totalPages = 1,
  value,
  onChange,
  disabled = false,
}) {
  const { t } = useI18n()
  const [sourceMode, setSourceMode] = useState('draw')
  const [inkColor, setInkColor] = useState(INK_COLORS[0])
  const [pageNum, setPageNum] = useState(1)
  const [applyAll, setApplyAll] = useState(false)
  const [preview, setPreview] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [sigPreviewUrl, setSigPreviewUrl] = useState('')
  const [sigAspect, setSigAspect] = useState(0.35)

  const padRef = useRef(null)
  const drawingRef = useRef(false)
  const hasStrokeRef = useRef(false)
  const pageBoxRef = useRef(null)
  const draggingSigRef = useRef(false)
  const latestValueRef = useRef(value)
  const pageNumRef = useRef(pageNum)
  const applyAllRef = useRef(applyAll)

  latestValueRef.current = value
  pageNumRef.current = pageNum
  applyAllRef.current = applyAll

  useEffect(() => {
    setPageNum(1)
  }, [file])

  useEffect(() => {
    let active = true
    if (!file) {
      setPreview(null)
      return undefined
    }
    setLoading(true)
    setError('')
    fetchPdfPagePreview(file, pageNum, 820)
      .then((data) => {
        if (active) setPreview(data)
      })
      .catch((err) => {
        if (active) setError(err.message || t('visual.previewFailed'))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [file, pageNum])

  function emitUpdate(patch, nextPageNum = pageNumRef.current, nextApplyAll = applyAllRef.current) {
    const next = { ...latestValueRef.current, ...patch }
    next.page = nextApplyAll ? 0 : nextPageNum
    latestValueRef.current = next
    onChange?.(next)
  }

  function changePage(nextPage) {
    setPageNum(nextPage)
    emitUpdate({}, nextPage, applyAllRef.current)
  }

  function toggleApplyAll(checked) {
    setApplyAll(checked)
    emitUpdate({}, pageNumRef.current, checked)
  }

  function getPadPos(event) {
    const canvas = padRef.current
    if (!canvas) return null
    const rect = canvas.getBoundingClientRect()
    return {
      x: ((event.clientX - rect.left) / rect.width) * canvas.width,
      y: ((event.clientY - rect.top) / rect.height) * canvas.height,
    }
  }

  function handlePadDown(event) {
    if (disabled) return
    const pos = getPadPos(event)
    if (!pos) return
    const ctx = padRef.current.getContext('2d')
    ctx.strokeStyle = inkColor
    ctx.lineWidth = 3.2
    ctx.lineCap = 'round'
    ctx.lineJoin = 'round'
    ctx.beginPath()
    ctx.moveTo(pos.x, pos.y)
    drawingRef.current = true
    hasStrokeRef.current = true
    event.currentTarget.setPointerCapture?.(event.pointerId)
  }

  function handlePadMove(event) {
    if (!drawingRef.current) return
    const pos = getPadPos(event)
    if (!pos) return
    const ctx = padRef.current.getContext('2d')
    ctx.lineTo(pos.x, pos.y)
    ctx.stroke()
  }

  function handlePadUp() {
    if (!drawingRef.current) return
    drawingRef.current = false
    if (!hasStrokeRef.current || !padRef.current) return
    const dataUrl = padRef.current.toDataURL('image/png')
    setSigPreviewUrl(dataUrl)
    setSigAspect(padRef.current.height / padRef.current.width)
    emitUpdate({ dataUrl, file: null })
  }

  function handleClearPad() {
    const canvas = padRef.current
    if (canvas) {
      const ctx = canvas.getContext('2d')
      ctx.clearRect(0, 0, canvas.width, canvas.height)
    }
    hasStrokeRef.current = false
    setSigPreviewUrl('')
    emitUpdate({ dataUrl: '', file: null })
  }

  function handleUploadSignature(event) {
    const picked = event.target.files?.[0]
    event.target.value = ''
    if (!picked) return
    const reader = new FileReader()
    reader.onload = () => {
      const url = String(reader.result || '')
      const img = new Image()
      img.onload = () => {
        if (img.width > 0) setSigAspect(img.height / img.width)
      }
      img.src = url
      setSigPreviewUrl(url)
      emitUpdate({ file: picked, dataUrl: '' })
    }
    reader.readAsDataURL(picked)
  }

  function moveSignatureFromEvent(event) {
    const rect = pageBoxRef.current?.getBoundingClientRect()
    if (!rect || rect.width <= 0 || rect.height <= 0) return
    const widthRatio = value.width || 0.25
    const x = Math.max(0, Math.min(1 - widthRatio, (event.clientX - rect.left) / rect.width - widthRatio / 2))
    const y = Math.max(0, Math.min(0.92, (event.clientY - rect.top) / rect.height - 0.04))
    emitUpdate({
      x: Number(x.toFixed(4)),
      y: Number(y.toFixed(4)),
    })
  }

  const pageCount = preview?.total_pages || totalPages || 1
  const widthPct = (value.width || 0.25) * 100

  return (
    <div className="space-y-3 rounded-[4px] border border-[var(--border)] bg-[var(--bg-panel)] p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-1 rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] p-0.5 text-[12px]">
          <button
            type="button"
            onClick={() => setSourceMode('draw')}
            className={`inline-flex items-center gap-1.5 rounded-[4px] px-2.5 py-1 ${
              sourceMode === 'draw'
                ? 'bg-[var(--accent)] font-medium text-[var(--accent-fg)]'
                : 'text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]'
            }`}
          >
            <PenTool className="h-3.5 w-3.5" />
            {t('visual.drawSignature')}
          </button>
          <button
            type="button"
            onClick={() => setSourceMode('upload')}
            className={`inline-flex items-center gap-1.5 rounded-[4px] px-2.5 py-1 ${
              sourceMode === 'upload'
                ? 'bg-[var(--accent)] font-medium text-[var(--accent-fg)]'
                : 'text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]'
            }`}
          >
            <Upload className="h-3.5 w-3.5" />
            {t('visual.uploadSignature')}
          </button>
        </div>

        {sourceMode === 'draw' && (
          <div className="flex items-center gap-2">
            <div className="flex items-center gap-1.5">
              {INK_COLORS.map((color) => (
                <button
                  key={color}
                  type="button"
                  onClick={() => setInkColor(color)}
                  aria-label={color}
                  className="h-5 w-5 rounded-[4px] border border-[var(--border)]"
                  style={{
                    backgroundColor: color,
                    outline: inkColor === color ? '2px solid var(--accent)' : undefined,
                    outlineOffset: inkColor === color ? '1px' : undefined,
                  }}
                />
              ))}
            </div>
            <button
              type="button"
              onClick={handleClearPad}
              className="inline-flex items-center gap-1 rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] px-2.5 py-1 text-[12px] text-[var(--text-primary)] hover:bg-[var(--bg-hover)]"
            >
              <Eraser className="h-3.5 w-3.5" />
              {t('visual.clearPad')}
            </button>
          </div>
        )}
      </div>

      <div
        className={`overflow-hidden rounded-[4px] border border-[var(--border)] bg-white ${
          sourceMode === 'draw' ? '' : 'hidden'
        }`}
      >
        <canvas
          ref={padRef}
          width={520}
          height={140}
          onPointerDown={handlePadDown}
          onPointerMove={handlePadMove}
          onPointerUp={handlePadUp}
          onPointerCancel={handlePadUp}
          onPointerLeave={handlePadUp}
          className="block h-28 w-full cursor-crosshair touch-none"
        />
      </div>
      {sourceMode === 'upload' && (
        <label className="flex cursor-pointer items-center justify-center gap-2 rounded-[4px] border border-dashed border-[var(--border)] bg-[var(--bg-canvas)] px-4 py-4 text-[13px] text-[var(--text-primary)] hover:bg-[var(--bg-hover)]">
          <Upload className="h-4 w-4 text-[var(--text-secondary)]" />
          <span>{value.file ? value.file.name : t('visual.pickSignatureImage')}</span>
          <input
            type="file"
            accept=".png,.jpg,.jpeg,.webp"
            onChange={handleUploadSignature}
            className="hidden"
          />
        </label>
      )}

      <div className="flex flex-wrap items-center justify-between gap-2 text-[12px]">
        <label className="inline-flex cursor-pointer items-center gap-2 text-[var(--text-primary)]">
          <input
            type="checkbox"
            checked={applyAll}
            onChange={(e) => toggleApplyAll(e.target.checked)}
            className="h-3.5 w-3.5"
            style={{ accentColor: 'var(--accent)' }}
          />
          <span>{t('visual.applyAllPages')}</span>
        </label>

        <div className="flex items-center gap-2">
          <span className="text-[var(--text-secondary)]">{t('visual.sigSize')}</span>
          <input
            type="range"
            min="0.1"
            max="0.6"
            step="0.02"
            value={value.width || 0.25}
            onChange={(e) => emitUpdate({ width: Number(e.target.value) })}
            className="w-24"
            style={{ accentColor: 'var(--accent)' }}
          />
          <span className="w-8 text-right tabular-nums text-[var(--text-primary)]">
            {Math.round(widthPct)}%
          </span>
        </div>

        <div className="flex items-center gap-1 rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] px-1 py-0.5">
          <button
            type="button"
            disabled={pageNum <= 1 || loading}
            onClick={() => changePage(Math.max(1, pageNum - 1))}
            aria-label={t('visual.prevPage')}
            className="rounded-[4px] p-1 text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] disabled:opacity-35"
          >
            <ChevronLeft className="h-3.5 w-3.5" />
          </button>
          <span className="min-w-10 text-center tabular-nums text-[var(--text-primary)]">
            {pageNum} / {pageCount}
          </span>
          <button
            type="button"
            disabled={pageNum >= pageCount || loading}
            onClick={() => changePage(Math.min(pageCount, pageNum + 1))}
            aria-label={t('visual.nextPage')}
            className="rounded-[4px] p-1 text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] disabled:opacity-35"
          >
            <ChevronRight className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {loading && !preview && (
        <div className="flex items-center justify-center gap-2 py-6 text-[13px] text-[var(--text-secondary)]">
          <Loader2 className="h-4 w-4 animate-spin text-[var(--text-secondary)]" />
          <span>{t('visual.loadingPage')}</span>
        </div>
      )}

      {error && <div className="studio-badge-warn rounded-[4px] px-3 py-2 text-[13px]">{error}</div>}

      {preview && (
        <div className="space-y-1">
          <p className="text-[12px] text-[var(--text-muted)]">{t('visual.placeSignatureHint')}</p>
          <div className="flex justify-center overflow-auto rounded-[4px] border border-[var(--border)] bg-[var(--bg-canvas)] p-2">
            <div
              ref={pageBoxRef}
              onPointerDown={(e) => {
                if (disabled) return
                draggingSigRef.current = true
                moveSignatureFromEvent(e)
                e.currentTarget.setPointerCapture?.(e.pointerId)
              }}
              onPointerMove={(e) => {
                if (draggingSigRef.current) moveSignatureFromEvent(e)
              }}
              onPointerUp={() => {
                draggingSigRef.current = false
              }}
              onPointerCancel={() => {
                draggingSigRef.current = false
              }}
              className="relative max-w-full cursor-pointer select-none touch-none"
            >
              <img
                src={preview.data_url}
                alt={t('visual.pageLabel', { page: pageNum })}
                draggable={false}
                className="block max-h-[340px] w-auto border border-[var(--border)]"
              />
              {sigPreviewUrl && (
                <div
                  className="pointer-events-none absolute rounded-[4px] border border-[var(--accent)] bg-white/50 p-0.5"
                  style={{
                    left: `${(value.x ?? 0.65) * 100}%`,
                    top: `${(value.y ?? 0.78) * 100}%`,
                    width: `${widthPct}%`,
                    aspectRatio: `${1 / Math.max(sigAspect, 0.12)}`,
                  }}
                >
                  <img src={sigPreviewUrl} alt="" className="h-full w-full object-contain" />
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
