import { memo, useMemo } from 'react'
import { useI18n } from '../i18n/I18nContext'
import ToolIcon from './ToolIcon'

function getMissingRequirementLabel(tool, health, externalTools, t) {
  if (!tool.requiresTool || !health) return null
  if (externalTools[tool.requiresTool]?.available) return null
  if (tool.requiresTool === 'libreoffice') {
    return t('engines.libreofficeRequired')
  }
  if (tool.requiresTool === 'ghostscript') {
    return t('engines.ghostscriptRequired')
  }
  return null
}

function ToolRow({ tool, missingLabel, onSelectTool }) {
  return (
    <button
      type="button"
      onClick={() => onSelectTool(tool)}
      className="grid w-full grid-cols-[24px_1fr] items-center gap-x-3 gap-y-0.5 rounded-[4px] border-b border-[var(--border)] px-2 py-2 text-left last:border-b-0 hover:bg-[var(--bg-hover)] sm:grid-cols-[24px_minmax(180px,224px)_1fr_auto]"
    >
      <ToolIcon tool={tool} size="xs" />
      <span className="truncate text-[14px] font-medium text-[var(--text-primary)]">
        {tool.title}
      </span>
      <span className="col-start-2 truncate text-[13px] text-[var(--text-secondary)] sm:col-start-auto sm:text-[14px]">
        {tool.description}
      </span>
      {missingLabel && (
        <span className="hidden shrink-0 text-[12px] text-[var(--text-muted)] sm:inline">
          {missingLabel}
        </span>
      )}
    </button>
  )
}

function ToolGrid({
  categories,
  tools,
  health,
  groupByCategory = false,
  emptyMessage,
  onSelectTool,
}) {
  const { t } = useI18n()
  const externalTools = health?.external_tools || {}
  const grouped = useMemo(() => {
    const map = new Map()
    for (const tool of tools) {
      const list = map.get(tool.categoryId)
      if (list) {
        list.push(tool)
      } else {
        map.set(tool.categoryId, [tool])
      }
    }
    return map
  }, [tools])

  if (tools.length === 0) {
    return (
      <div className="py-12 text-center text-[14px] text-[var(--text-muted)]">
        {emptyMessage || t('grid.empty')}
      </div>
    )
  }

  if (groupByCategory) {
    return (
      <div className="flex flex-col">
        {categories.map((category) => {
          const categoryTools = grouped.get(category.id) || []
          if (categoryTools.length === 0) return null

          return (
            <section key={category.id} className="mb-4 last:mb-0">
              <h3 className="border-b border-[var(--border)] px-2 pb-1 text-[13px] font-semibold text-[var(--text-secondary)]">
                {category.title}
              </h3>
              <div>
                {categoryTools.map((tool) => (
                  <ToolRow
                    key={tool.id}
                    tool={tool}
                    missingLabel={getMissingRequirementLabel(tool, health, externalTools, t)}
                    onSelectTool={onSelectTool}
                  />
                ))}
              </div>
            </section>
          )
        })}
      </div>
    )
  }

  return (
    <div className="border-t border-[var(--border)]">
      {tools.map((tool) => (
        <ToolRow
          key={tool.id}
          tool={tool}
          missingLabel={getMissingRequirementLabel(tool, health, externalTools, t)}
          onSelectTool={onSelectTool}
        />
      ))}
    </div>
  )
}

export default memo(ToolGrid)
