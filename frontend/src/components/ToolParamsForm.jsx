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
        <label className="flex cursor-pointer items-center gap-2 text-[14px] text-[var(--text-primary)]">
          <input
            id={inputId}
            type="checkbox"
            disabled={disabled}
            checked={Boolean(value)}
            onChange={(e) => onChange(param.name, e.target.checked)}
            className="h-4 w-4 rounded-[4px] disabled:opacity-50"
            style={{ accentColor: 'var(--accent)' }}
          />
          <span>{param.label}</span>
        </label>
        {hasError && (
          <p id={errorId} role="alert" className="text-[12px]" style={{ color: 'var(--err-text)' }}>
            {error}
          </p>
        )}
      </div>
    )
  }

  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between gap-2">
        <label htmlFor={inputId} className="text-[13px] font-medium text-[var(--text-primary)]">
          {param.label}
          {param.required && (
            <span className="ml-1 text-[var(--text-secondary)]">*</span>
          )}
        </label>
        {param.type === 'range' && (
          <span className="text-[13px] font-medium tabular-nums text-[var(--text-primary)]">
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
          className="studio-input w-full rounded-[4px] px-3 py-1.5 text-[14px] disabled:opacity-50"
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
          className="studio-input w-full rounded-[4px] px-3 py-1.5 text-[14px] disabled:opacity-50"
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
            className="studio-input w-full rounded-[4px] py-1.5 pl-3 pr-9 text-[14px] disabled:opacity-50"
            style={errorStyle}
          />
          <button
            type="button"
            disabled={disabled}
            onClick={() => onTogglePassword(param.name)}
            aria-label={showPassword ? t('params.hidePassword') : t('params.showPassword')}
            className="absolute right-1 top-1/2 flex h-7 w-7 -translate-y-1/2 items-center justify-center rounded-[4px] text-[var(--text-muted)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)] disabled:opacity-40"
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
          className="studio-input w-full rounded-[4px] px-3 py-1.5 text-[14px] disabled:opacity-50"
          style={errorStyle}
        />
      )}

      {hasHint && (
        <p id={hintId} className="text-[12px] leading-relaxed text-[var(--text-muted)]">
          {param.hint}
        </p>
      )}

      {hasError && (
        <p id={errorId} role="alert" className="text-[12px]" style={{ color: 'var(--err-text)' }}>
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
    <div className="space-y-3 rounded-[4px] border border-[var(--border)] bg-[var(--bg-panel)] p-4">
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
        <div className="border-t border-[var(--border)] pt-3">
          <button
            type="button"
            disabled={disabled}
            onClick={() => setAdvancedOpen((prev) => !prev)}
            aria-expanded={showAdvanced}
            className="flex w-full items-center gap-1.5 text-[13px] font-medium text-[var(--text-secondary)] hover:text-[var(--text-primary)] disabled:opacity-50"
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
