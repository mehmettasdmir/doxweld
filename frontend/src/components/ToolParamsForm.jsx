import { ChevronDown, ChevronRight, Eye, EyeOff } from 'lucide-react'
import { useState } from 'react'
import { useI18n } from '../i18n/I18nContext'

function ParamControl({
  param,
  value,
  error,
  options,
  disabled,
  showPassword,
  onTogglePassword,
  onChange,
  t,
}) {
  const inputId = `param-${param.name}`
  const errorId = `param-err-${param.name}`
  const hintId = `param-hint-${param.name}`
  const hasError = Boolean(error)
  const hasHint = Boolean(param.hint)
  const describedBy = [hasError ? errorId : null, hasHint ? hintId : null].filter(Boolean).join(' ') || undefined
  const errorStyle = hasError ? { borderColor: 'var(--err-border)' } : undefined

  if (param.type === 'checkbox') {
    return (
      <div className="space-y-1">
        <label className="flex cursor-pointer items-center gap-2.5 text-xs text-[var(--text-primary)]">
          <input
            id={inputId}
            type="checkbox"
            disabled={disabled}
            checked={Boolean(value)}
            onChange={(e) => onChange(param.name, e.target.checked)}
            className="h-4 w-4 rounded disabled:opacity-50"
            style={{ accentColor: 'var(--accent)' }}
          />
          <span>{param.label}</span>
        </label>
        {hasError && (
          <p id={errorId} role="alert" className="text-[11px]" style={{ color: 'var(--err-text)' }}>
            {error}
          </p>
        )}
      </div>
    )
  }

  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between">
        <label htmlFor={inputId} className="text-xs font-medium text-[var(--text-primary)]">
          {param.label}
          {param.required && (
            <span className="ml-1" style={{ color: 'var(--accent)' }}>
              *
            </span>
          )}
        </label>
        {param.type === 'range' && (
          <span className="text-xs font-semibold tabular-nums" style={{ color: 'var(--accent-text)' }}>
            {value}
          </span>
        )}
      </div>

      {param.type === 'select' && (
        <select
          id={inputId}
          value={value}
          disabled={disabled}
          aria-invalid={hasError || undefined}
          aria-describedby={describedBy}
          aria-required={param.required || undefined}
          onChange={(e) => onChange(param.name, e.target.value)}
          className="studio-input w-full rounded-xl px-3 py-2 text-xs transition disabled:opacity-50"
          style={errorStyle}
        >
          {(options || param.options || []).map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
      )}

      {param.type === 'textarea' && (
        <textarea
          id={inputId}
          rows={3}
          value={value}
          disabled={disabled}
          placeholder={param.placeholder || ''}
          aria-invalid={hasError || undefined}
          aria-describedby={describedBy}
          aria-required={param.required || undefined}
          onChange={(e) => onChange(param.name, e.target.value)}
          className="studio-input w-full rounded-xl px-3 py-2 text-xs transition disabled:opacity-50"
          style={errorStyle}
        />
      )}

      {param.type === 'range' && (
        <input
          id={inputId}
          type="range"
          min={param.min}
          max={param.max}
          step={param.step}
          value={value}
          disabled={disabled}
          aria-describedby={describedBy}
          onChange={(e) => onChange(param.name, Number(e.target.value))}
          className="w-full disabled:opacity-50"
          style={{ accentColor: 'var(--accent)' }}
        />
      )}

      {param.type === 'password' && (
        <div className="relative">
          <input
            id={inputId}
            type={showPassword ? 'text' : 'password'}
            value={value}
            disabled={disabled}
            placeholder={param.placeholder || ''}
            aria-invalid={hasError || undefined}
            aria-describedby={describedBy}
            aria-required={param.required || undefined}
            onChange={(e) => onChange(param.name, e.target.value)}
            className="studio-input w-full rounded-xl py-2 pl-3 pr-10 text-xs transition disabled:opacity-50"
            style={errorStyle}
          />
          <button
            type="button"
            disabled={disabled}
            onClick={() => onTogglePassword(param.name)}
            aria-label={showPassword ? t('params.hidePassword') : t('params.showPassword')}
            className="absolute right-1.5 top-1/2 flex min-h-7 min-w-7 -translate-y-1/2 items-center justify-center rounded p-1.5 text-[var(--text-muted)] transition hover:text-[var(--text-primary)] disabled:opacity-40"
          >
            {showPassword ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
          </button>
        </div>
      )}

      {(param.type === 'text' || param.type === 'number') && (
        <input
          id={inputId}
          type={param.type}
          value={value}
          min={param.min}
          max={param.max}
          step={param.step}
          disabled={disabled}
          placeholder={param.placeholder || ''}
          aria-invalid={hasError || undefined}
          aria-describedby={describedBy}
          aria-required={param.required || undefined}
          onChange={(e) =>
            onChange(
              param.name,
              param.type === 'number'
                ? e.target.value === ''
                  ? ''
                  : Number(e.target.value)
                : e.target.value,
            )
          }
          className="studio-input w-full rounded-xl px-3 py-2 text-xs transition disabled:opacity-50"
          style={errorStyle}
        />
      )}

      {hasHint && (
        <p id={hintId} className="text-[11px] leading-relaxed text-[var(--text-muted)]">
          {param.hint}
        </p>
      )}

      {hasError && (
        <p id={errorId} role="alert" className="text-[11px]" style={{ color: 'var(--err-text)' }}>
          {error}
        </p>
      )}
    </div>
  )
}

export default function ToolParamsForm({
  params,
  values,
  fieldErrors = {},
  dynamicOptions = {},
  disabled = false,
  onChange,
}) {
  const { t } = useI18n()
  const [advancedOpen, setAdvancedOpen] = useState(false)
  const [visiblePasswords, setVisiblePasswords] = useState({})

  if (!params || params.length === 0) {
    return null
  }

  const visibleParams = params.filter(
    (param) => !param.showWhen || values[param.showWhen.field] === param.showWhen.value,
  )
  const standardParams = visibleParams.filter((param) => !param.advanced)
  const advancedParams = visibleParams.filter((param) => param.advanced)
  const hasAdvancedError = advancedParams.some((param) => Boolean(fieldErrors[param.name]))
  const showAdvanced = advancedOpen || hasAdvancedError

  function togglePassword(name) {
    setVisiblePasswords((prev) => ({ ...prev, [name]: !prev[name] }))
  }

  return (
    <div className="space-y-3 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-surface)] p-4">
      {standardParams.map((param) => (
        <ParamControl
          key={param.name}
          param={param}
          value={values[param.name]}
          error={fieldErrors[param.name]}
          options={dynamicOptions[param.name]}
          disabled={disabled}
          showPassword={Boolean(visiblePasswords[param.name])}
          onTogglePassword={togglePassword}
          onChange={onChange}
          t={t}
        />
      ))}

      {advancedParams.length > 0 && (
        <div className="border-t border-[var(--border-subtle)] pt-2.5">
          <button
            type="button"
            disabled={disabled}
            onClick={() => setAdvancedOpen((prev) => !prev)}
            aria-expanded={showAdvanced}
            className="flex w-full items-center gap-1.5 text-[11px] font-semibold text-[var(--text-secondary)] transition hover:text-[var(--text-primary)] disabled:opacity-50"
          >
            {showAdvanced ? (
              <ChevronDown className="h-3.5 w-3.5 text-[var(--text-muted)]" />
            ) : (
              <ChevronRight className="h-3.5 w-3.5 text-[var(--text-muted)]" />
            )}
            {t('params.advancedAreas')}
          </button>
          {showAdvanced && (
            <div className="mt-3 space-y-3">
              {advancedParams.map((param) => (
                <ParamControl
                  key={param.name}
                  param={param}
                  value={values[param.name]}
                  error={fieldErrors[param.name]}
                  options={dynamicOptions[param.name]}
                  disabled={disabled}
                  showPassword={Boolean(visiblePasswords[param.name])}
                  onTogglePassword={togglePassword}
                  onChange={onChange}
                  t={t}
                />
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
