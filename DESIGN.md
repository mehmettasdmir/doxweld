# Doxweld Design System — Obsidian Precision Press

## Identity & Mark
- **Brand Mark:** **Doxweld Forge** (`frontend/src/components/BrandMark.jsx`, `frontend/public/favicon.svg`, `scripts/generate_icon.py` → `assets/doxweld.ico`).
- **Metaphor:** Two precision-beveled document plates interlocked into a geometric **"D"** monogram, fused across the diagonal by a luminous forged vermilion-ember weld seam.
- **Asset Parity:** Sidebar vector mark, browser favicon, and 4x-supersampled multi-resolution Windows `.ico` (`16, 24, 32, 48, 64, 128, 256`) share the exact same silhouette and palette.

## Modes & Dual Theme
- **Dark Studio (`:root`, default):** Obsidian graphite surfaces designed for long offline desktop sessions without eye strain.
- **Daylight Paper (`:root[data-theme="light"]`):** Warm archival paper neutrals with crisp ink contrast for bright office lighting.
- Theme preference persists in `localStorage` (`doxweld_theme`); layout preference (`matrix` / `cards`) persists in `doxweld_view_mode`.

## Color Tokens (`frontend/src/index.css`)

| Token | Dark Studio | Daylight Paper | Role |
| :--- | :--- | :--- | :--- |
| `--bg-canvas` | `#0e0f13` | `#f3f1ec` | Outer window canvas |
| `--bg-rail` | `#13151b` | `#ebe8e0` | Left navigation rail |
| `--bg-surface` | `#171a21` | `#f7f5f0` | Main workspace & header |
| `--bg-elevated` | `#1e222b` | `#ffffff` | Cards, columns, modals |
| `--bg-input` | `#101217` | `#ffffff` | Search inputs & controls |
| `--text-primary` | `#f4f5f7` | `#14161c` | Titles & primary labels |
| `--text-secondary` | `#b4bac6` | `#434957` | Descriptions & secondary nav |
| `--text-muted` | `#8b93a5` | `#5b6272` | Metadata, hints, section headers |
| `--accent` | `#cc361c` | `#d43b1f` | Primary CTA & active weld accent (5.11:1 / 4.72:1 AA) |
| `--accent-hover` | `#b62d16` | `#b83017` | CTA hover state (6.22:1 AA) |
| `--ok-text` | `#6ee7b7` | `#065f46` | Ready / verified / saved states |
| `--warn-text` | `#fcd34d` | `#92400e` | Optional/missing engine warnings |
| `--err-text` | `#fca5a5` | `#991b1b` | Validation & runtime errors |
| `--info-text` | `#7dd3fc` | `#075985` | Offline Python fallback badges |

## Typography (100% Offline)
- **Display & Headings:** `"Segoe UI Variable Display", "Segoe UI Variable Text", "Segoe UI", system-ui, sans-serif`
- **Body & Controls:** `"Segoe UI Variable Text", "Segoe UI", system-ui, sans-serif`
- **Shortcuts & Hashes:** `"Cascadia Code", Consolas, ui-monospace, monospace`
- Tabular numerals (`tabular-nums`) on all counters, page numbers, progress percentages, and timestamps.

## Iconography (`frontend/src/components/ToolIcon.jsx`)
- All **36 tools** use authored squircle SVG icons (`rx="8"`) with consistent top inner bevel rims (`rgba(255,255,255,0.24)`) and optical centering.
- Category dot accents: Office to PDF (`#2563eb`), Other to PDF (`#9333ea`), PDF to Other (`#0891b2`), Organize & Security (`#0d9488`), PDF Tools (`#e04428`).

## Layout & Surfaces
- Persistent left rail (`lg:w-64`, collapses to compact top bar + scrollable category chips below `1024px`).
- Sticky command header with live search (`Ctrl K`), Matrix / Cards view switcher, and primary file picker CTA.
- Compact smart drop strip that expands into an active document dock when a file is loaded; clicking any compatible tool carries the loaded file automatically with a compact single-file card inside the modal.
- 5-column workbench matrix (36 tools) or 3-column detail cards above a quiet Tool Inspector + Recent Activity deck.
- All dialogs (`ToolModal`, `UpdateModal`) use `role="dialog"`, `aria-modal="true"`, Escape-to-close, Tab focus trap, body scroll lock, and semantic status banners.

## Accessibility & Motion
- Global `:focus-visible` vermilion ring (`2px solid var(--focus-ring)`).
- Full `TR` / `EN` key parity (`464` keys each).
- All 14 checked dark/light contrast pairs pass WCAG AA (`>= 4.5:1`).
- `@media (prefers-reduced-motion: reduce)` collapses transitions and animations.
