import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { TOOLS } from '../src/data/toolsCatalog.js'
import tr from '../src/i18n/tr.js'
import en from '../src/i18n/en.js'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const repoRoot = path.resolve(__dirname, '../..')

function collectKeys(obj, prefix = '') {
  const out = []
  for (const [key, value] of Object.entries(obj)) {
    const full = prefix ? `${prefix}.${key}` : key
    if (value && typeof value === 'object' && !Array.isArray(value)) {
      out.push(...collectKeys(value, full))
    } else {
      out.push(full)
    }
  }
  return out
}

function collectBackendRoutes() {
  const routersDir = path.join(repoRoot, 'backend', 'routers')
  const routes = new Set()
  for (const file of fs.readdirSync(routersDir)) {
    if (!file.endsWith('.py')) continue
    const content = fs.readFileSync(path.join(routersDir, file), 'utf8')
    const prefixMatch = content.match(/APIRouter\([^)]*prefix="([^"]+)"/)
    if (!prefixMatch) continue
    const prefix = prefixMatch[1]
    const matches = content.matchAll(/@router\.(?:post|get|put|delete)\("([^"]+)"\)/g)
    for (const match of matches) {
      routes.add(`${prefix}${match[1]}`)
    }
  }
  return routes
}

const errors = []

const trKeys = new Set(collectKeys(tr))
const enKeys = new Set(collectKeys(en))
for (const key of trKeys) {
  if (!enKeys.has(key)) errors.push(`Missing in en.js: ${key}`)
}
for (const key of enKeys) {
  if (!trKeys.has(key)) errors.push(`Missing in tr.js: ${key}`)
}

const iconSource = fs.readFileSync(
  path.join(repoRoot, 'frontend', 'src', 'components', 'ToolIcon.jsx'),
  'utf8',
)
const iconCases = new Set(
  Array.from(iconSource.matchAll(/case '([^']+)':/g), (match) => match[1]),
)
const backendRoutes = collectBackendRoutes()

const seenIds = new Set()
for (const tool of TOOLS) {
  if (seenIds.has(tool.id)) errors.push(`Duplicate tool id: ${tool.id}`)
  seenIds.add(tool.id)
  if (!tr.tools?.[tool.id]) errors.push(`Missing TR translation for tool: ${tool.id}`)
  if (!en.tools?.[tool.id]) errors.push(`Missing EN translation for tool: ${tool.id}`)
  if (!iconCases.has(tool.id)) errors.push(`Missing ToolIcon case for tool: ${tool.id}`)
  if (!backendRoutes.has(tool.endpoint)) {
    errors.push(`Endpoint not found in backend routers: ${tool.id} -> ${tool.endpoint}`)
  }
}

if (errors.length > 0) {
  console.error('Frontend verification failed:')
  for (const err of errors) {
    console.error(`- ${err}`)
  }
  process.exit(1)
}

console.log(`OK: ${TOOLS.length} tools verified, ${trKeys.size} TR/EN keys in exact parity.`)
