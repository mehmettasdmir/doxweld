function SheetLines({ x, y, w, stroke = '#9aa1b2' }) {
  return (
    <g stroke={stroke} strokeWidth="1.7" strokeLinecap="round">
      <line x1={x} y1={y} x2={x + w} y2={y} />
      <line x1={x} y1={y + 4.4} x2={x + w} y2={y + 4.4} />
      <line x1={x} y1={y + 8.8} x2={x + w * 0.68} y2={y + 8.8} />
    </g>
  )
}

function BadgeGlyph({ id, textColor = '#ffffff' }) {
  switch (id) {
    case 'word-to-pdf':
    case 'pdf-to-word':
      return (
        <text x="11.5" y="25.2" textAnchor="middle" fill={textColor} fontSize="10.2" fontWeight="800" fontFamily="Segoe UI, Arial, sans-serif">
          W
        </text>
      )
    case 'excel-to-pdf':
    case 'pdf-to-excel':
      return (
        <text x="11.5" y="25.2" textAnchor="middle" fill={textColor} fontSize="10.2" fontWeight="800" fontFamily="Segoe UI, Arial, sans-serif">
          X
        </text>
      )
    case 'ppt-to-pdf':
    case 'pdf-to-ppt':
      return (
        <text x="11.5" y="25.2" textAnchor="middle" fill={textColor} fontSize="10.2" fontWeight="800" fontFamily="Segoe UI, Arial, sans-serif">
          P
        </text>
      )
    case 'openoffice-to-pdf':
      return (
        <path d="M7.5 22.8c2-1.8 3.6-1.6 4.4-.2 1.2-2.2 2.9-2.8 4.4-2.1" fill="none" stroke={textColor} strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
      )
    case 'publisher-to-pdf':
      return (
        <text x="11.5" y="25" textAnchor="middle" fill={textColor} fontSize="8.2" fontWeight="800" fontFamily="Segoe UI, Arial, sans-serif">
          Pu
        </text>
      )
    case 'iwork-to-pdf':
      return (
        <g fill={textColor}>
          <path d="M12.2 19.3c.7-.8 1.2-1.7 1-2.5-.9.1-1.9.6-2.5 1.4-.6.6-1 1.6-.9 2.4.9.1 1.8-.5 2.4-1.3Z" />
          <path d="M14.3 23.2c0-1 .8-1.8 1.4-2.1-.7-.9-1.8-1.2-2.5-1.2-.8 0-1.4.4-1.8.4-.4 0-1-.4-1.7-.4-1.2 0-2.5 1-2.5 2.9 0 1.6 1 3.7 2.2 3.7.5 0 .9-.3 1.4-.3s.9.3 1.4.3c1 0 1.8-1.3 2.2-2.3-.7-.3-1.1-.6-1.1-1Z" />
        </g>
      )
    case 'html-to-pdf':
      return (
        <g fill="none" stroke={textColor} strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
          <polyline points="9.2,19.4 6.7,21.7 9.2,24" />
          <line x1="12.5" y1="18.6" x2="10.7" y2="24.8" />
          <polyline points="13.9,19.4 16.4,21.7 13.9,24" />
        </g>
      )
    case 'image-to-pdf':
    case 'pdf-to-jpg':
    case 'pdf-to-png':
      return (
        <g>
          <path d="M6.4 25.1l3.6-4.2 2.4 2.7 1.9-2.2 2.4 3.7H6.4Z" fill={textColor} />
          <circle cx="9.2" cy="18.8" r="1.45" fill={textColor} />
        </g>
      )
    case 'autocad-to-pdf':
      return (
        <text x="11.5" y="25.2" textAnchor="middle" fill={textColor} fontSize="9.8" fontWeight="800" fontFamily="Segoe UI, Arial, sans-serif">
          A
        </text>
      )
    case 'ebook-to-pdf':
      return (
        <g fill="none" stroke={textColor} strokeWidth="1.65" strokeLinejoin="round">
          <path d="M6.8 18.7c2-.5 3.6 0 4.7 1.1v5.9c-1.1-1-2.7-1.4-4.7-1V18.7Z" />
          <path d="M16.2 18.7c-2-.5-3.6 0-4.7 1.1v5.9c1.1-1 2.7-1.4 4.7-1V18.7Z" />
        </g>
      )
    case 'dicom-to-pdf':
      return (
        <text x="11.5" y="25.2" textAnchor="middle" fill={textColor} fontSize="9.8" fontWeight="800" fontFamily="Segoe UI, Arial, sans-serif">
          D
        </text>
      )
    case 'eps-to-pdf':
      return (
        <text x="11.5" y="25.2" textAnchor="middle" fill={textColor} fontSize="9.8" fontWeight="800" fontFamily="Segoe UI, Arial, sans-serif">
          E
        </text>
      )
    case 'pdf-to-pdfa':
      return (
        <text x="11.5" y="25.1" textAnchor="middle" fill={textColor} fontSize="9.6" fontWeight="800" fontFamily="Segoe UI, Arial, sans-serif">
          A
        </text>
      )
    default:
      return null
  }
}

function ToPdfIcon({ id, badgeBg, textColor = '#ffffff' }) {
  return (
    <svg viewBox="0 0 36 36" className="h-full w-full" aria-hidden="true">
      <rect x="11" y="4.5" width="19.5" height="24" rx="4" fill="#2b303d" stroke="#50576a" strokeWidth="1.35" />
      <SheetLines x={15.5} y={11} w={10.5} stroke="#9ca3b5" />
      <rect x="3" y="13" width="17" height="17" rx="4" fill={badgeBg} />
      <BadgeGlyph id={id} textColor={textColor} />
    </svg>
  )
}

function FromPdfIcon({ id, badgeBg, textColor = '#ffffff' }) {
  return (
    <svg viewBox="0 0 36 36" className="h-full w-full" aria-hidden="true">
      <rect x="3.5" y="13" width="16.5" height="16.5" rx="4" fill={badgeBg} />
      <BadgeGlyph id={id} textColor={textColor} />
      <rect x="12.5" y="5" width="19" height="23.5" rx="4" fill="#f4f6fa" stroke="#cbd2df" strokeWidth="1.1" />
      <SheetLines x={16.5} y={11.8} w={10.8} stroke="#5c6475" />
    </svg>
  )
}

function ExtractImagesIcon() {
  return (
    <svg viewBox="0 0 36 36" className="h-full w-full" aria-hidden="true">
      <rect x="11.5" y="5" width="18.5" height="18.5" rx="4" fill="#2b303d" stroke="#50576a" strokeWidth="1.3" />
      <path d="M18.5 14.5l6.2-5.5M20.5 8.8h4.5v4.5" fill="none" stroke="#c4c9d6" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
      <rect x="3.5" y="13.5" width="16.5" height="16.5" rx="4" fill="#9333ea" />
      <path d="M6.4 25.1l3.6-4.2 2.4 2.7 1.9-2.2 2.4 3.7H6.4Z" fill="#ffffff" />
      <circle cx="9.2" cy="18.8" r="1.45" fill="#ffffff" />
    </svg>
  )
}

function SolidTile({ color, children }) {
  return (
    <svg viewBox="0 0 36 36" className="h-full w-full" aria-hidden="true">
      <rect x="2.5" y="2.5" width="31" height="31" rx="5" fill={color} />
      {children}
    </svg>
  )
}

function renderToolSvg(id) {
  switch (id) {
    case 'word-to-pdf':
      return <ToPdfIcon id={id} badgeBg="#2563eb" />
    case 'excel-to-pdf':
      return <ToPdfIcon id={id} badgeBg="#16a34a" />
    case 'ppt-to-pdf':
      return <ToPdfIcon id={id} badgeBg="#ea580c" />
    case 'openoffice-to-pdf':
      return <ToPdfIcon id={id} badgeBg="#0284c7" />
    case 'publisher-to-pdf':
      return <ToPdfIcon id={id} badgeBg="#b7e1cb" textColor="#143226" />
    case 'iwork-to-pdf':
      return <ToPdfIcon id={id} badgeBg="#e2e5ec" textColor="#1f2430" />
    case 'html-to-pdf':
      return <ToPdfIcon id={id} badgeBg="#dc4c3e" />
    case 'image-to-pdf':
      return <ToPdfIcon id={id} badgeBg="#9333ea" />
    case 'autocad-to-pdf':
      return <ToPdfIcon id={id} badgeBg="#f9bcc8" textColor="#4a1522" />
    case 'ebook-to-pdf':
      return <ToPdfIcon id={id} badgeBg="#d97706" />
    case 'dicom-to-pdf':
      return <ToPdfIcon id={id} badgeBg="#0891b2" />
    case 'eps-to-pdf':
      return <ToPdfIcon id={id} badgeBg="#b6bcf9" textColor="#1e2246" />

    case 'pdf-to-word':
      return <FromPdfIcon id={id} badgeBg="#2563eb" />
    case 'pdf-to-excel':
      return <FromPdfIcon id={id} badgeBg="#16a34a" />
    case 'pdf-to-ppt':
      return <FromPdfIcon id={id} badgeBg="#ea580c" />
    case 'pdf-to-jpg':
      return <FromPdfIcon id={id} badgeBg="#9333ea" />
    case 'pdf-to-png':
      return <FromPdfIcon id={id} badgeBg="#7c3aed" />
    case 'extract-images':
      return <ExtractImagesIcon />
    case 'pdf-to-pdfa':
      return <FromPdfIcon id={id} badgeBg="#e2e5ec" textColor="#1f2430" />

    case 'merge-pdf':
      return (
        <SolidTile color="#d97706">
          <rect x="10" y="9.5" width="11.5" height="12.5" rx="2.2" fill="none" stroke="#ffffff" strokeWidth="2.1" />
          <rect x="14.5" y="14" width="11.5" height="12.5" rx="2.2" fill="#ffffff" />
        </SolidTile>
      )
    case 'split-pdf':
      return (
        <SolidTile color="#d97706">
          <rect x="11.2" y="9" width="13.6" height="18" rx="2.2" fill="none" stroke="#ffffff" strokeWidth="2.1" />
          <line x1="12.2" y1="24.4" x2="23.8" y2="11.6" stroke="#ffffff" strokeWidth="2.1" strokeLinecap="round" />
        </SolidTile>
      )
    case 'organize-pdf':
      return (
        <SolidTile color="#d97706">
          <rect x="9.5" y="9.5" width="7.2" height="7.2" rx="1.8" fill="#ffffff" />
          <rect x="19.3" y="9.5" width="7.2" height="7.2" rx="1.8" fill="none" stroke="#ffffff" strokeWidth="2" />
          <rect x="9.5" y="19.3" width="7.2" height="7.2" rx="1.8" fill="none" stroke="#ffffff" strokeWidth="2" />
          <rect x="19.3" y="19.3" width="7.2" height="7.2" rx="1.8" fill="#ffffff" />
        </SolidTile>
      )
    case 'protect-pdf':
      return (
        <SolidTile color="#0d9488">
          <path d="M13.5 16v-2.7a4.5 4.5 0 0 1 9 0V16" fill="none" stroke="#ffffff" strokeWidth="2.2" strokeLinecap="round" />
          <rect x="10.8" y="15.8" width="14.4" height="10.8" rx="2.6" fill="#ffffff" />
          <circle cx="18" cy="21" r="1.7" fill="#0d9488" />
        </SolidTile>
      )
    case 'unlock-pdf':
      return (
        <SolidTile color="#0d9488">
          <circle cx="18" cy="13.6" r="4.1" fill="none" stroke="#ffffff" strokeWidth="2.2" />
          <line x1="18" y1="17.8" x2="18" y2="26.4" stroke="#ffffff" strokeWidth="2.2" strokeLinecap="round" />
          <line x1="18" y1="22.4" x2="21.6" y2="22.4" stroke="#ffffff" strokeWidth="2.1" strokeLinecap="round" />
          <line x1="18" y1="25.8" x2="21.6" y2="25.8" stroke="#ffffff" strokeWidth="2.1" strokeLinecap="round" />
        </SolidTile>
      )
    case 'redact-pdf':
      return (
        <SolidTile color="#0d9488">
          <path d="M21.8 10.2l4 4-9.8 9.8-5.1 1.1 1.1-5.1z" fill="#ffffff" />
          <line x1="11" y1="26.8" x2="25.5" y2="26.8" stroke="#ffffff" strokeWidth="2.1" strokeLinecap="round" />
        </SolidTile>
      )
    case 'sign-pdf':
      return (
        <SolidTile color="#0d9488">
          <path d="M10.4 23.8c2.2-4.7 4.4-4.7 5.2-.8.6 2.8 2.2-1.8 4.2-2.6 1.6-.6 2.4 1.6 5.6 1.1" fill="none" stroke="#ffffff" strokeWidth="2.1" strokeLinecap="round" strokeLinejoin="round" />
          <path d="M21 9.5l3.5 3.5-6.6 6.6-4.2.8.8-4.2z" fill="#ffffff" />
        </SolidTile>
      )
    case 'clean-metadata-pdf':
      return (
        <SolidTile color="#0d9488">
          <path d="M11 9.5h8.8l5.2 5.2v11.8H11z" fill="none" stroke="#ffffff" strokeWidth="2" strokeLinejoin="round" />
          <path d="M19 17.8l1.1 2.2 2.2 1.1-2.2 1.1-1.1 2.2-1.1-2.2-2.2-1.1 2.2-1.1z" fill="#ffffff" />
          <line x1="14" y1="14.5" x2="18.2" y2="14.5" stroke="#ffffff" strokeWidth="1.9" strokeLinecap="round" />
        </SolidTile>
      )
    case 'general-converter':
      return (
        <SolidTile color="#e04428">
          <rect x="10.4" y="9.5" width="15.2" height="17" rx="2.2" fill="none" stroke="#ffffff" strokeWidth="2.1" />
          <polyline points="20.4,22 25.4,22 25.4,26.5" fill="none" stroke="#ffffff" strokeWidth="2.1" strokeLinecap="round" strokeLinejoin="round" />
        </SolidTile>
      )
    case 'compress-pdf':
      return (
        <SolidTile color="#e04428">
          <g stroke="#ffffff" strokeWidth="2.15" strokeLinecap="round" strokeLinejoin="round" fill="none">
            <line x1="10.5" y1="10.5" x2="16" y2="16" />
            <polyline points="12,16 16,16 16,12" />
            <line x1="25.5" y1="25.5" x2="20" y2="20" />
            <polyline points="24,20 20,20 20,24" />
          </g>
        </SolidTile>
      )
    case 'delete-pages':
      return (
        <SolidTile color="#e04428">
          <g stroke="#ffffff" strokeWidth="2.5" strokeLinecap="round">
            <line x1="12.6" y1="12.6" x2="23.4" y2="23.4" />
            <line x1="23.4" y1="12.6" x2="12.6" y2="23.4" />
          </g>
        </SolidTile>
      )
    case 'rotate-pdf':
      return (
        <SolidTile color="#e04428">
          <path d="M24.2 15.5a6.8 6.8 0 1 0 .5 5.4" fill="none" stroke="#ffffff" strokeWidth="2.2" strokeLinecap="round" />
          <polyline points="21.5,11.2 24.5,15.6 19.6,16.5" fill="none" stroke="#ffffff" strokeWidth="2.15" strokeLinecap="round" strokeLinejoin="round" />
        </SolidTile>
      )
    case 'flatten-pdf':
      return (
        <SolidTile color="#e04428">
          <g stroke="#ffffff" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" fill="none">
            <line x1="18" y1="9.5" x2="18" y2="20.4" />
            <polyline points="13.5,16.4 18,21 22.5,16.4" />
            <line x1="11" y1="25.5" x2="25" y2="25.5" />
          </g>
        </SolidTile>
      )
    case 'repair-pdf':
      return (
        <SolidTile color="#e04428">
          <path
            d="M22.2 10.6a4.4 4.4 0 0 0-5.4 5.4l-6 6a1.9 1.9 0 0 0 2.7 2.7l6-6a4.4 4.4 0 0 0 5.4-5.4l-2.4 2.4-2.7-2.7 2.4-2.4Z"
            fill="none"
            stroke="#ffffff"
            strokeWidth="2"
            strokeLinejoin="round"
          />
        </SolidTile>
      )
    case 'print-ready-pdf':
      return (
        <SolidTile color="#e04428">
          <path d="M13 10h10v5H13z" fill="none" stroke="#ffffff" strokeWidth="2" strokeLinejoin="round" />
          <rect x="9.5" y="15" width="17" height="7.5" rx="2" fill="none" stroke="#ffffff" strokeWidth="2" />
          <rect x="13" y="20" width="10" height="6.5" rx="1" fill="#ffffff" />
          <circle cx="22.8" cy="18" r="1" fill="#e04428" />
        </SolidTile>
      )
    case 'watermark-pdf':
      return (
        <SolidTile color="#e04428">
          <path d="M18 9.5c3.4 4.3 6 7.5 6 10.6a6 6 0 1 1-12 0c0-3.1 2.6-6.3 6-10.6z" fill="none" stroke="#ffffff" strokeWidth="2.15" strokeLinejoin="round" />
          <path d="M15.2 20.6a2.8 2.8 0 0 0 2.8 2.6" fill="none" stroke="#ffffff" strokeWidth="2" strokeLinecap="round" />
        </SolidTile>
      )
    case 'page-numbers-pdf':
      return (
        <SolidTile color="#e04428">
          <g stroke="#ffffff" strokeWidth="2.15" strokeLinecap="round">
            <line x1="15.2" y1="10.5" x2="13.4" y2="25.5" />
            <line x1="22.6" y1="10.5" x2="20.8" y2="25.5" />
            <line x1="10.5" y1="15" x2="25.5" y2="15" />
            <line x1="10.2" y1="21" x2="25.2" y2="21" />
          </g>
        </SolidTile>
      )
    case 'ocr-pdf':
      return (
        <SolidTile color="#e04428">
          <g stroke="#ffffff" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" fill="none">
            <path d="M9.5 13.5v-4h4M22.5 9.5h4v4M26.5 22.5v4h-4M13.5 26.5h-4v-4" />
            <line x1="12.5" y1="16" x2="23.5" y2="16" />
            <line x1="12.5" y1="20" x2="20.5" y2="20" />
          </g>
        </SolidTile>
      )
    case 'batch-process':
      return (
        <SolidTile color="#e04428">
          <g stroke="#ffffff" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" fill="none">
            <rect x="9.5" y="10" width="12.5" height="14" rx="2" />
            <path d="M15 14h11.5v12.5H15z" fill="#e04428" />
            <line x1="18" y1="18.2" x2="23.5" y2="18.2" />
            <line x1="18" y1="22" x2="22" y2="22" />
          </g>
        </SolidTile>
      )
    case 'compare-pdf':
      return (
        <SolidTile color="#0d9488">
          <g stroke="#ffffff" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" fill="none">
            <rect x="8.8" y="10" width="7.4" height="16" rx="1.6" />
            <rect x="19.8" y="10" width="7.4" height="16" rx="1.6" />
            <line x1="18" y1="8.5" x2="18" y2="27.5" strokeDasharray="2.2 2.4" />
          </g>
        </SolidTile>
      )
    case 'annotate-pdf':
      return (
        <SolidTile color="#0d9488">
          <g stroke="#ffffff" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" fill="none">
            <line x1="10.5" y1="12" x2="21.5" y2="12" />
            <line x1="16" y1="12" x2="16" y2="24" />
            <path d="M22 19.5l3.5 3.5-4.5 1.2z" fill="#ffffff" stroke="none" />
          </g>
        </SolidTile>
      )
    default:
      return (
        <SolidTile color="#52525b">
          <rect x="12" y="9" width="12" height="18" rx="2" fill="#ffffff" />
        </SolidTile>
      )
  }
}

export default function ToolIcon({ tool, size = 'md' }) {
  const sizeClass =
    size === 'lg'
      ? 'h-12 w-12'
      : size === 'sm'
        ? 'h-7 w-7'
        : size === 'xs'
          ? 'h-6 w-6'
          : 'h-9 w-9'

  return (
    <div className={`shrink-0 ${sizeClass}`}>
      {renderToolSvg(tool.id)}
    </div>
  )
}
