import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { checkForUpdates, fetchHealth, fetchLaunchFiles } from './api/client'
import CommandBar from './components/CommandBar'
import ExternalToolBanner from './components/ExternalToolBanner'
import GlobalDropOverlay from './components/GlobalDropOverlay'
import QuickDropBar from './components/QuickDropBar'
import Sidebar from './components/Sidebar'
import StudioBottomDeck from './components/StudioBottomDeck'
import ToolGrid from './components/ToolGrid'
import ToolModal from './components/ToolModal'
import UpdateModal from './components/UpdateModal'
import { CATEGORIES, TOOLS } from './data/toolsCatalog'
import { useI18n } from './i18n/I18nContext'

const RECENT_STORAGE_KEY = 'doxweld_recent_jobs'
const AUTO_CHECK_UPDATES_KEY = 'doxweld_auto_check_updates'
const THEME_STORAGE_KEY = 'doxweld_theme'
const VIEW_MODE_STORAGE_KEY = 'doxweld_view_mode'
const IMAGE_EXTENSIONS = new Set(['.png', '.jpg', '.jpeg', '.webp', '.bmp', '.tiff', '.tif', '.gif'])

function loadTheme() {
  try {
    const param = new URLSearchParams(window.location.search).get('theme')
    if (param === 'light' || param === 'dark') {
      return param
    }
    return localStorage.getItem(THEME_STORAGE_KEY) === 'light' ? 'light' : 'dark'
  } catch {
    return 'dark'
  }
}

function loadViewMode() {
  try {
    return localStorage.getItem(VIEW_MODE_STORAGE_KEY) === 'cards' ? 'cards' : 'matrix'
  } catch {
    return 'matrix'
  }
}

function loadAutoCheckUpdates() {
  try {
    return localStorage.getItem(AUTO_CHECK_UPDATES_KEY) === 'true'
  } catch {
    return false
  }
}

function loadRecentJobs() {
  try {
    const raw = localStorage.getItem(RECENT_STORAGE_KEY)
    const parsed = raw ? JSON.parse(raw) : []
    return Array.isArray(parsed) ? parsed.slice(0, 5) : []
  } catch {
    return []
  }
}

function matchesQuery(text, rawQuery) {
  const haystackTr = text.toLocaleLowerCase('tr-TR')
  const haystackAscii = text.toLowerCase()
  const needleTr = rawQuery.toLocaleLowerCase('tr-TR')
  const needleAscii = rawQuery.toLowerCase()
  return haystackTr.includes(needleTr) || haystackAscii.includes(needleAscii)
}

function getFileExtension(filename) {
  const index = (filename || '').lastIndexOf('.')
  return index >= 0 ? filename.slice(index).toLowerCase() : ''
}

function getMatchingTools(file) {
  if (!file) return []
  const ext = getFileExtension(file.name)
  if (!ext) return []
  const preferredOrder = [
    'compress-pdf',
    'pdf-to-word',
    'split-pdf',
    'merge-pdf',
    'pdf-to-jpg',
    'protect-pdf',
  ]
  const matched = TOOLS.filter((tool) => {
    if (!tool.accept) return false
    const allowed = tool.accept.split(',').map((part) => part.trim().toLowerCase())
    return allowed.includes(ext)
  })
  matched.sort((a, b) => {
    const ai = preferredOrder.indexOf(a.id)
    const bi = preferredOrder.indexOf(b.id)
    return (ai === -1 ? 99 : ai) - (bi === -1 ? 99 : bi)
  })
  return matched
}

export default function App() {
  const { t, localizeCategory, localizeTool } = useI18n()
  const [health, setHealth] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(true)
  const [activeCategory, setActiveCategory] = useState('all')
  const [query, setQuery] = useState('')
  const [selectedToolId, setSelectedToolId] = useState(null)
  const [modalInitialFiles, setModalInitialFiles] = useState([])
  const [hoveredToolId, setHoveredToolId] = useState(null)
  const [quickDropFile, setQuickDropFile] = useState(null)
  const [recentJobs, setRecentJobs] = useState(loadRecentJobs)
  const [refreshKey, setRefreshKey] = useState(0)
  const [globalDragging, setGlobalDragging] = useState(false)
  const [updateModalOpen, setUpdateModalOpen] = useState(false)
  const [updateInfo, setUpdateInfo] = useState(null)
  const [autoCheckUpdates, setAutoCheckUpdates] = useState(loadAutoCheckUpdates)
  const [theme, setTheme] = useState(loadTheme)
  const [layoutPreference, setLayoutPreference] = useState(loadViewMode)
  const dragDepthRef = useRef(0)
  const searchInputRef = useRef(null)

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    document.documentElement.style.colorScheme = theme
    try {
      localStorage.setItem(THEME_STORAGE_KEY, theme)
    } catch {
    }
  }, [theme])

  function handleChangeLayout(nextMode) {
    setLayoutPreference(nextMode)
    try {
      localStorage.setItem(VIEW_MODE_STORAGE_KEY, nextMode)
    } catch {
    }
  }

  const localizedCategories = useMemo(
    () => CATEGORIES.map((cat) => localizeCategory(cat)),
    [localizeCategory],
  )
  const localizedTools = useMemo(
    () => TOOLS.map((tool) => localizeTool(tool)),
    [localizeTool],
  )
  const selectedTool = useMemo(
    () => (selectedToolId ? localizedTools.find((tool) => tool.id === selectedToolId) || null : null),
    [localizedTools, selectedToolId],
  )
  const hoveredTool = useMemo(
    () => (hoveredToolId ? localizedTools.find((tool) => tool.id === hoveredToolId) || null : null),
    [localizedTools, hoveredToolId],
  )

  const handleQuickDropFiles = useCallback((fileList) => {
    const incoming = Array.from(fileList || [])
    if (incoming.length === 0) return

    if (incoming.length >= 2) {
      const allPdfs = incoming.every((f) => getFileExtension(f.name) === '.pdf')
      if (allPdfs) {
        setQuickDropFile(null)
        setModalInitialFiles(incoming)
        setSelectedToolId('merge-pdf')
        return
      }
      const allImages = incoming.every((f) => IMAGE_EXTENSIONS.has(getFileExtension(f.name)))
      if (allImages) {
        setQuickDropFile(null)
        setModalInitialFiles(incoming)
        setSelectedToolId('image-to-pdf')
        return
      }
    }

    const first = incoming[0]
    const matches = getMatchingTools(first).filter((tItem) => tItem.id !== 'general-converter')
    if (matches.length === 1) {
      setQuickDropFile(null)
      setModalInitialFiles([first])
      setSelectedToolId(matches[0].id)
      return
    }
    setQuickDropFile(first)
  }, [])

  async function loadHealth(forceRefresh = false) {
    setLoading(true)
    setError(null)
    if (forceRefresh) {
      setRefreshKey((prev) => prev + 1)
    }
    try {
      const data = await fetchHealth(forceRefresh)
      setHealth(data)
    } catch (err) {
      setHealth(null)
      setError(err.message || t('errors.localEngineUnreachable'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadHealth(false)
    fetchLaunchFiles()
      .then((incoming) => {
        if (incoming.length > 0) {
          handleQuickDropFiles(incoming)
        }
      })
      .catch(() => {})
  }, [])

  useEffect(() => {
    if (!autoCheckUpdates) return undefined
    let cancelled = false
    checkForUpdates()
      .then((data) => {
        if (!cancelled && data?.configured) {
          setUpdateInfo(data)
        }
      })
      .catch(() => {})
    return () => {
      cancelled = true
    }
  }, [autoCheckUpdates])

  function handleToggleAutoCheckUpdates(enabled) {
    setAutoCheckUpdates(enabled)
    try {
      localStorage.setItem(AUTO_CHECK_UPDATES_KEY, enabled ? 'true' : 'false')
    } catch {
    }
  }

  useEffect(() => {
    function handleKeyDown(event) {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
        if (selectedTool) return
        event.preventDefault()
        searchInputRef.current?.focus()
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [selectedTool])

  useEffect(() => {
    function hasFiles(event) {
      return Boolean(event.dataTransfer?.types?.includes('Files'))
    }
    function resetDrag() {
      dragDepthRef.current = 0
      setGlobalDragging(false)
    }
    function onDragEnter(event) {
      if (!hasFiles(event)) return
      event.preventDefault()
      if (selectedTool) return
      dragDepthRef.current += 1
      setGlobalDragging(true)
    }
    function onDragOver(event) {
      if (!hasFiles(event)) return
      event.preventDefault()
    }
    function onDragLeave(event) {
      if (!hasFiles(event)) return
      if (selectedTool) return
      dragDepthRef.current = Math.max(0, dragDepthRef.current - 1)
      if (dragDepthRef.current === 0) {
        setGlobalDragging(false)
      }
    }
    function onDrop(event) {
      if (!hasFiles(event)) return
      event.preventDefault()
      resetDrag()
      if (selectedTool) return
      if (event.dataTransfer?.files?.length > 0) {
        handleQuickDropFiles(event.dataTransfer.files)
      }
    }
    window.addEventListener('dragenter', onDragEnter)
    window.addEventListener('dragover', onDragOver)
    window.addEventListener('dragleave', onDragLeave)
    window.addEventListener('drop', onDrop)
    window.addEventListener('blur', resetDrag)
    return () => {
      resetDrag()
      window.removeEventListener('dragenter', onDragEnter)
      window.removeEventListener('dragover', onDragOver)
      window.removeEventListener('dragleave', onDragLeave)
      window.removeEventListener('drop', onDrop)
      window.removeEventListener('blur', resetDrag)
    }
  }, [selectedTool, handleQuickDropFiles])

  const filteredTools = useMemo(() => {
    const trimmed = query.trim()
    if (trimmed) {
      return localizedTools.filter(
        (tool) =>
          matchesQuery(tool.title, trimmed) ||
          matchesQuery(tool.description, trimmed) ||
          matchesQuery(tool.accept || '', trimmed),
      )
    }
    return activeCategory === 'all'
      ? localizedTools
      : localizedTools.filter((tool) => tool.categoryId === activeCategory)
  }, [activeCategory, localizedTools, query])

  const matchingTools = useMemo(() => {
    const matchedIds = new Set(getMatchingTools(quickDropFile).map((item) => item.id))
    return getMatchingTools(quickDropFile)
      .map((item) => localizedTools.find((lt) => lt.id === item.id))
      .filter((item) => item && matchedIds.has(item.id))
  }, [quickDropFile, localizedTools])
  const highlightedIds = useMemo(
    () => (quickDropFile ? new Set(matchingTools.map((tool) => tool.id)) : null),
    [quickDropFile, matchingTools],
  )

  const externalTools = health?.external_tools || {}
  const readyCount = localizedTools.filter(
    (tool) => !tool.requiresTool || Boolean(externalTools[tool.requiresTool]?.available),
  ).length

  const activeCategoryObj = localizedCategories.find((cat) => cat.id === activeCategory)
  const isSearching = query.trim().length > 0
  const showViewSwitch = activeCategory === 'all' && !isSearching
  const viewMode = showViewSwitch ? layoutPreference : 'cards'
  const viewTitle = isSearching
    ? t('commandBar.searchResultsTitle', { query: query.trim() })
    : activeCategoryObj
      ? activeCategoryObj.shortTitle || activeCategoryObj.title
      : t('commandBar.allToolsTitle')
  const viewSubtitle = isSearching
    ? activeCategory !== 'all'
      ? `${t('commandBar.searchResultsCount', { count: filteredTools.length })} · ${t('commandBar.searchingAllCategories')}`
      : t('commandBar.searchResultsCount', { count: filteredTools.length })
    : loading && !health
      ? t('commandBar.checkingEngines')
      : t('commandBar.readyCount', { ready: readyCount, total: localizedTools.length })

  function handleSelectTool(tool) {
    if (quickDropFile && highlightedIds?.has(tool.id)) {
      setModalInitialFiles([quickDropFile])
    } else {
      setModalInitialFiles([])
    }
    setSelectedToolId(tool.id)
  }

  function handleOpenToolWithFile(tool, file) {
    setModalInitialFiles([file])
    setSelectedToolId(tool.id)
  }

  function handleSwitchTool(toolId, filesToCarry = []) {
    if (localizedTools.some((tool) => tool.id === toolId)) {
      setModalInitialFiles(filesToCarry)
      setSelectedToolId(toolId)
    }
  }

  function handleSelectToolById(toolId) {
    const found = localizedTools.find((tool) => tool.id === toolId)
    if (found) {
      handleSelectTool(found)
    }
  }

  function handleJobComplete(entry) {
    setRecentJobs((prev) => {
      const next = [entry, ...prev].slice(0, 5)
      try {
        localStorage.setItem(RECENT_STORAGE_KEY, JSON.stringify(next))
      } catch {
      }
      return next
    })
  }

  function handleClearRecent() {
    setRecentJobs([])
    try {
      localStorage.removeItem(RECENT_STORAGE_KEY)
    } catch {
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-[var(--bg-canvas)] text-[var(--text-primary)] lg:flex-row">
      <Sidebar
        categories={localizedCategories}
        tools={localizedTools}
        activeCategory={activeCategory}
        onSelectCategory={(id) => {
          setActiveCategory(id)
          setHoveredToolId(null)
        }}
        onSelectTool={handleSelectTool}
        health={health}
        error={error}
        loading={loading}
        onRefresh={() => loadHealth(true)}
        onOpenUpdates={() => setUpdateModalOpen(true)}
        updateAvailable={Boolean(updateInfo?.update_available)}
        theme={theme}
        onToggleTheme={() => setTheme((prev) => (prev === 'dark' ? 'light' : 'dark'))}
      />

      <div className="flex min-w-0 flex-1 flex-col bg-[var(--bg-surface)]">
        <CommandBar
          title={viewTitle}
          subtitle={viewSubtitle}
          query={query}
          onQueryChange={setQuery}
          searchInputRef={searchInputRef}
          onPickFile={(file) => handleQuickDropFiles([file])}
          showViewSwitch={showViewSwitch}
          layoutPreference={layoutPreference}
          onChangeLayout={handleChangeLayout}
        />

        <main className="mx-auto flex w-full max-w-[1440px] flex-1 flex-col gap-4 px-4 py-4 sm:px-6 sm:py-5">
          {error && (
            <div role="alert" className="studio-badge-err rounded-xl px-4 py-3 text-xs">
              {t('errors.localEngineDown', { detail: error })}
            </div>
          )}

          <ExternalToolBanner health={health} refreshKey={refreshKey} />

          <QuickDropBar
            quickDropFile={quickDropFile}
            matchingTools={matchingTools}
            onQuickDropFiles={handleQuickDropFiles}
            onClearQuickDrop={() => setQuickDropFile(null)}
            onOpenToolWithFile={handleOpenToolWithFile}
          />

          <ToolGrid
            categories={localizedCategories}
            tools={filteredTools}
            health={health}
            viewMode={viewMode}
            showCategoryBadge={isSearching}
            onSelectTool={handleSelectTool}
            onHoverTool={(tool) => setHoveredToolId(tool?.id || null)}
            highlightedIds={highlightedIds}
          />

          <StudioBottomDeck
            categories={localizedCategories}
            tools={localizedTools}
            health={health}
            hoveredTool={hoveredTool}
            recentJobs={recentJobs}
            onSelectToolById={handleSelectToolById}
            onClearRecent={handleClearRecent}
          />
        </main>
      </div>

      <GlobalDropOverlay visible={globalDragging} />

      {selectedTool && (
        <ToolModal
          key={`${selectedTool.id}-${modalInitialFiles.length}-${modalInitialFiles[0]?.name || ''}`}
          tool={selectedTool}
          health={health}
          initialFiles={modalInitialFiles}
          onJobComplete={handleJobComplete}
          onRefreshHealth={() => loadHealth(true)}
          onSwitchTool={handleSwitchTool}
          onClose={() => {
            setSelectedToolId(null)
            setModalInitialFiles([])
          }}
        />
      )}

      <UpdateModal
        open={updateModalOpen}
        onClose={() => setUpdateModalOpen(false)}
        currentVersion={health?.version || '1.0.0'}
        autoCheckEnabled={autoCheckUpdates}
        onToggleAutoCheck={handleToggleAutoCheckUpdates}
        initialInfo={updateInfo}
        onUpdateInfo={setUpdateInfo}
      />
    </div>
  )
}
