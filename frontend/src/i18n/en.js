export default {
  meta: {
    locale: 'en-US',
    appName: 'Doxweld',
    tagline: 'Desktop Studio',
  },
  sidebar: {
    refreshTitle: 'Refresh engine status',
    langSwitchLabel: 'Switch interface language',
    allTools: 'All Tools',
    categories: 'Categories',
    quickAccess: 'Quick Access',
    localEngine: 'Local Engine',
    active: 'Active',
    error: 'Error',
    starting: 'Starting',
    missing: 'Missing',
    ready: 'Ready',
    shortEngine: 'Engine',
    offlineNote: '100% Offline · Files stay on this device',
    checkUpdates: 'Check for Updates',
    updateReady: 'Update Available',
    themeDark: 'Dark',
    themeLight: 'Light',
    toggleTheme: 'Toggle theme',
    statusTitle: 'Engine status',
    langTr: 'Türkçe',
    langEn: 'English',
  },
  commandBar: {
    allToolsTitle: 'All Tools',
    searchResultsTitle: 'Results for "{query}"',
    searchResultsCount: '{count} tools matched',
    searchingAllCategories: 'Searching all categories',
    checkingEngines: 'Checking local tool engines...',
    readyCount: '{ready} / {total} tools ready offline',
    searchPlaceholder: 'Search tools or formats...',
    searchAriaLabel: 'Search tools or formats',
    clearSearch: 'Clear search',
    selectFile: 'Select File',
    viewSwitchLabel: 'Switch layout view',
    viewMatrix: 'Category matrix view',
    viewCards: 'Detailed cards view',
  },
  banner: {
    title: 'Optional system tools are missing (core Python PDF tools continue to work offline)',
    dismiss: 'Dismiss warning',
    libreofficeWarning:
      'LibreOffice (soffice) not found: modern Office/OpenOffice files (.docx, .xlsx, .pptx, .odt, .ods, .odp) convert via MS Office or the built-in Python engine; Publisher, iWork, DWG, and legacy (.doc, .xls, .ppt) files require LibreOffice.',
    ghostscriptWarning:
      'Ghostscript (gs) not found: required for EPS to PDF; PDF/A, compression, repair, and CMYK print-ready fall back to the built-in Python engine.',
  },
  errors: {
    localEngineDown:
      'Local processing engine is not responding ({detail}). Restart the app or refresh engine status.',
    localEngineUnreachable:
      'Could not reach the local processing engine. Restart the app or refresh engine status.',
    timeout:
      'Processing timed out. Try again with a smaller file.',
    failedHttp: 'Operation failed (HTTP {status})',
    saveFailedHttp: 'Could not save file (HTTP {status})',
    saveFailed: 'An error occurred while saving the file.',
    unexpected: 'An unexpected error occurred.',
    cancelled: 'Operation cancelled.',
  },
  progress: {
    starting: 'Starting...',
    preparing: 'Preparing file locally...',
    processing: 'Processing...',
    processingElapsed: 'Processing... ({seconds}s)',
    saving: 'Saving...',
    done: 'Done!',
  },
  engines: {
    offline: 'Offline',
    offlinePython: 'Offline Python Engine',
    libreoffice: 'LibreOffice',
    libreofficeRequired: 'LibreOffice Required',
    msOffice: 'MS Office',
    officeFallback: 'Offline (Python)',
    ghostscript: 'Ghostscript',
    ghostscriptRequired: 'Ghostscript Required',
    ghostscriptPlusPython: 'Ghostscript {version} + Python',
    dxfAndDwgReady: 'Python (DXF) + LibreOffice (DWG)',
    dxfOfflineDwgOptional: 'DXF offline · LibreOffice for DWG',
  },
  grid: {
    empty: 'No tools matched your search.',
  },
  deck: {
    supported: 'Supported:',
    fileDetected: 'File Detected — Matching Tools',
    fileReadyHint: 'Auto-loaded into any matching tool',
    selectedFileLabel: 'Selected file',
    compatibleCount: '{count} compatible tools',
    clearFile: 'Clear selected file',
    clear: 'Clear',
    noMatch: 'No tool directly matches this file extension.',
    dropTitle: 'Smart File Drop',
    dropSubtitle:
      'Drop one or more files — PDFs open in Merge PDF, images open in Image to PDF automatically.',
    dropCta: 'Browse Files',
    inspectorTitle: 'Tool Inspector',
    inspectorIdle:
      'Hover or focus any tool to inspect supported formats and its active engine.',
    recentTitle: 'Recent Activity',
    recentEmpty:
      'No completed jobs yet. Processed files appear here for quick re-access.',
    step1: 'Pick a category from the sidebar or a tool from the grid',
    step2: 'Review detected PDF details and adjust options',
    step3: 'Check output size and save directly to disk',
  },
  overlay: {
    title: 'Drop Your File',
    subtitle: 'Drop to show compatible tools.',
  },
  dropzone: {
    promptMultiple: 'Drag and drop files here, or browse',
    promptSingle: 'Drag and drop a file here, or browse',
    allFiles: 'All files',
    maxLabel: 'Max {max} MB',
    showAllFormats: 'Show all ({count})',
    hideFormats: 'Collapse',
    formatGroups: {
      pdf: 'PDF',
      office: 'Office / Documents',
      image: 'Images',
      other: 'Web / CAD / eBooks / Medical',
    },
    rejectedFormat: 'Unsupported file skipped: {files}',
    rejectedSize: 'File exceeding {max} MB skipped: {files}',
    totalCount: '{count} files · {size} / {max} MB',
    clearAll: 'Clear All',
    changeFile: 'Change',
    moveUp: 'Move up',
    moveDown: 'Move down',
    remove: 'Remove',
    moveUpAria: 'Move {name} up',
    moveDownAria: 'Move {name} down',
    removeAria: 'Remove {name}',
  },
  params: {
    showPassword: 'Show password',
    hidePassword: 'Hide password',
    advancedAreas: 'Advanced: Page Area Coordinates',
  },
  modal: {
    close: 'Close',
    cancel: 'Cancel',
    processing: 'Processing...',
    saveCopy: 'Save Copy',
    saving: 'Saving...',
    missingRequiredTitle: '{label} is not installed',
    missingRequiredBody:
      'Install {label} on this device to use this tool, then re-check engines.',
    recheckEngines: 'Re-check Engines',
    missingOptionalNote:
      '{label} is not installed; the built-in offline Python engine will be used.',
    missingOptionalOfficeNote:
      'LibreOffice and MS Office were not found; modern formats (.docx, .xlsx, .pptx, .odt, .ods, .odp, .csv, .txt, .rtf) convert using the built-in offline Python engine. Legacy binary formats (.doc, .xls, .ppt) require LibreOffice or MS Office.',
    inspecting: 'Reading PDF structure...',
    inspectError:
      'Could not read PDF structure — if the file is damaged, try Repair PDF.',
    encryptedUnlockReady: 'Encrypted PDF detected — ready to unlock',
    encryptedBlocked: 'Encrypted PDF detected — unlock it first',
    pageCount: '{count} pages',
    openInUnlock: 'Open in Unlock PDF',
    zeroRedactTitle: 'Warning: No matches found ({filename})',
    zeroRedactBody:
      'No text or area matched your query (0 areas redacted). Double-check keywords or coordinates before sharing.',
    sizeLabel: 'Size: {summary}',
    savedTo: 'Saved to: {path}',
    saveCancelled:
      'Save cancelled; use "Save Copy" to save the output again.',
    redactedCount: 'Redacted areas: {count}',
    cleanedMetaCount: 'Metadata fields removed: {count}',
    metadataPreviewTitle: 'Detected Metadata',
    metadataClean: 'No metadata or XMP data found in this document.',
    metadataXmpPresent: 'XMP XML metadata present',
  },
  validation: {
    minFiles: 'Please select at least {min} file(s).',
    htmlRequired: 'Select an HTML file or enter HTML content.',
    requiredField: '"{label}" is required.',
    passwordMismatch: 'Passwords do not match.',
    invalidNumber: 'Enter a valid number.',
    minNumber: 'Must be at least {min}.',
    maxNumber: 'Must be at most {max}.',
    pageRequired: 'Specify a page range.',
    invalidPageRange: 'Invalid page range: {token}',
    invalidPageOrder: 'Invalid page order: {token}',
    pageOutOfBounds: 'Page number exceeds document range (1-{max}): {token}',
    pageMinOne: 'Page number must be 1 or greater: {token}',
    invalidPageToken: 'Invalid page token: {token}',
    pageEmpty: 'Specify at least one valid page.',
    cannotDeleteAllPages:
      'You cannot delete every page. At least one page must remain.',
    redactMissing:
      'Enter at least one keyword or provide area coordinates under Advanced.',
    areasInvalidJson: 'Area coordinates must be valid JSON.',
    areasNotArray: 'Enter a JSON array containing at least one area object.',
    areasItemObject:
      'Each area must be a JSON object ({page, x0, y0, x1, y1}).',
    areasInvalidPage:
      'Each area "page" value must be 0 (all pages) or a positive page number.',
    areasInvalidCoord: 'Each area must include numeric coordinate "{key}".',
    organizeEmpty: 'At least one page must remain in the organize plan.',
    signRequired: 'Please draw a signature or upload a PNG/image file.',
  },
  fieldLabels: {
    user_password: 'Open Password',
    owner_password: 'Owner Password',
    password: 'PDF Password',
    pages: 'Pages',
    ranges: 'Page Ranges',
    dpi: 'Resolution (DPI)',
    quality: 'Quality',
    angle: 'Rotation Angle',
    file: 'File',
    files: 'Files',
    areas: 'Area Coordinates',
    keywords: 'Keywords',
    html_content: 'HTML Content',
    plan: 'Page Plan',
    signature: 'Signature Image',
    text: 'Watermark Text',
    opacity: 'Opacity',
    font_size: 'Font Size',
    color: 'Color',
    margin: 'Margin',
    start_number: 'Starting Number',
    format_template: 'Format Template',
  },
  visual: {
    previewFailed: 'Failed to load PDF preview.',
    loadingThumbnails: 'Rendering page thumbnails...',
    loadingPage: 'Loading page...',
    organizeHeader: 'Keeping {active} / {total} pages (drag to reorder)',
    selectHeader: '{count} / {total} pages selected (click to toggle)',
    selectAll: 'Select All',
    clearSelection: 'Clear',
    resetOrder: 'Reset',
    pageLabel: 'P. {page}',
    moveLeft: 'Move left',
    moveRight: 'Move right',
    rotate90: 'Rotate 90°',
    removePage: 'Remove page',
    restorePage: 'Restore page',
    loadMore: 'Load more ({shown} / {total})',
    redactHint: 'Drag on the page to draw a redaction box ({count} boxes)',
    clearPage: 'Clear Page',
    clearAllBoxes: 'Clear All Boxes',
    prevPage: 'Previous page',
    nextPage: 'Next page',
    removeBox: 'Remove box',
    drawSignature: 'Draw Signature',
    uploadSignature: 'Upload Image',
    clearPad: 'Clear',
    pickSignatureImage: 'Choose a PNG / JPG signature image',
    applyAllPages: 'Apply to all pages',
    sigSize: 'Size',
    placeSignatureHint: 'Click or drag on the page to position your signature.',
  },
  categories: {
    'office-to-pdf': {
      title: 'Office to PDF',
      shortTitle: 'Office to PDF',
    },
    'other-to-pdf': {
      title: 'Other to PDF',
      shortTitle: 'Other to PDF',
    },
    'pdf-to-other': {
      title: 'Convert from PDF',
      shortTitle: 'Convert from PDF',
    },
    'organize-security': {
      title: 'Organize & Security',
      shortTitle: 'Organize & Security',
    },
    'pdf-tools': {
      title: 'PDF Tools',
      shortTitle: 'PDF Tools',
    },
  },
  tools: {
    'word-to-pdf': {
      title: 'Word to PDF',
      description: 'Convert DOC, DOCX, RTF, and TXT documents to PDF.',
      actionLabel: 'Convert & Save',
    },
    'excel-to-pdf': {
      title: 'Excel to PDF',
      description: 'Convert XLS, XLSX, and CSV spreadsheets to PDF.',
      actionLabel: 'Convert & Save',
    },
    'ppt-to-pdf': {
      title: 'PowerPoint to PDF',
      description: 'Convert PPT and PPTX presentations to PDF.',
      actionLabel: 'Convert & Save',
    },
    'openoffice-to-pdf': {
      title: 'OpenOffice to PDF',
      description: 'Convert ODT, ODS, ODP, and ODG documents to PDF.',
      actionLabel: 'Convert & Save',
    },
    'publisher-to-pdf': {
      title: 'Publisher to PDF',
      description: 'Convert Microsoft Publisher (.pub) files to PDF.',
      actionLabel: 'Convert & Save',
    },
    'iwork-to-pdf': {
      title: 'iWork to PDF',
      description: 'Convert Apple Pages, Numbers, and Keynote files to PDF.',
      actionLabel: 'Convert & Save',
    },
    'html-to-pdf': {
      title: 'HTML to PDF',
      description: 'Convert HTML files or raw HTML markup into an A4 PDF document.',
      actionLabel: 'Convert & Save',
      params: {
        html_content: {
          label: 'HTML Content',
          placeholder: '<h1>Hello Doxweld</h1><p>Paste HTML markup here.</p>',
          hint: 'Used when no HTML file is selected above.',
        },
      },
    },
    'image-to-pdf': {
      title: 'Image to PDF',
      description: 'Combine PNG, JPG, WebP, BMP, and TIFF images into a single PDF.',
      actionLabel: 'Create PDF & Save',
      params: {
        page_size: {
          label: 'Page Size',
          options: {
            fit: 'Fit to Image Size',
            a4: 'A4 (210 × 297 mm)',
            letter: 'Letter (8.5 × 11 in)',
          },
        },
      },
    },
    'autocad-to-pdf': {
      title: 'AutoCAD to PDF',
      description: 'Convert DXF drawings offline (DWG requires LibreOffice).',
      actionLabel: 'Convert & Save',
    },
    'ebook-to-pdf': {
      title: 'eBooks to PDF',
      description: 'Convert EPUB e-books into a readable A4 PDF document.',
      actionLabel: 'Convert & Save',
    },
    'dicom-to-pdf': {
      title: 'DICOM to PDF',
      description: 'Convert medical DICOM (.dcm) images with metadata into a PDF report.',
      actionLabel: 'Convert & Save',
    },
    'eps-to-pdf': {
      title: 'EPS to PDF',
      description: 'Convert PostScript / EPS vector files to PDF.',
      actionLabel: 'Convert & Save',
    },
    'pdf-to-word': {
      title: 'PDF to Word',
      description: 'Convert PDF documents into editable DOCX files.',
      actionLabel: 'Convert & Save',
    },
    'pdf-to-excel': {
      title: 'PDF to Excel',
      description: 'Extract PDF tables and text rows into an XLSX workbook.',
      actionLabel: 'Convert & Save',
    },
    'pdf-to-ppt': {
      title: 'PDF to PowerPoint',
      description: 'Turn each PDF page into a PPTX slide with speaker notes.',
      actionLabel: 'Convert & Save',
      params: {
        dpi: {
          label: 'Slide Resolution (DPI)',
          hint: '150 DPI balances clarity and size for on-screen presentations.',
        },
      },
    },
    'pdf-to-jpg': {
      title: 'PDF to JPG',
      description: 'Export PDF pages as JPG images (ZIP archive for multiple pages).',
      actionLabel: 'Convert & Save',
      params: {
        dpi: {
          label: 'Resolution (DPI)',
          hint: '72 for screen, 150 for general use, 300 for print.',
        },
        quality: {
          label: 'JPEG Quality (20-100)',
          hint: '85 gives the best balance between image clarity and file size.',
        },
      },
    },
    'pdf-to-png': {
      title: 'PDF to PNG',
      description: 'Export PDF pages as lossless PNG images (ZIP archive for multiple pages).',
      actionLabel: 'Convert & Save',
      params: {
        dpi: {
          label: 'Resolution (DPI)',
          hint: '72 for screen, 150 for general use, 300 for sharp text and diagrams.',
        },
      },
    },
    'extract-images': {
      title: 'Extract PDF Images',
      description: 'Save all embedded images inside a PDF at original quality as a ZIP.',
      actionLabel: 'Extract & Save',
    },
    'pdf-to-pdfa': {
      title: 'PDF to PDF/A',
      description: 'Convert PDF files to PDF/A standard for long-term archiving.',
      actionLabel: 'Create PDF/A & Save',
      params: {
        conformance: {
          label: 'PDF/A Standard',
          hint: 'PDF/A-2b is recommended for most archives; choose 3b if attachments are needed.',
          options: {
            '1b': 'PDF/A-1b (Broadest compatibility)',
            '2b': 'PDF/A-2b (Recommended)',
            '3b': 'PDF/A-3b (Allows attachments)',
          },
        },
      },
    },
    'merge-pdf': {
      title: 'Merge PDF',
      description: 'Combine multiple PDF files into one document in your chosen order.',
      actionLabel: 'Merge & Save',
    },
    'split-pdf': {
      title: 'Split PDF',
      description: 'Split a PDF by page ranges or into individual single-page PDFs.',
      actionLabel: 'Split & Save',
      params: {
        mode: {
          label: 'Split Mode',
          options: {
            ranges: 'By Page Ranges',
            every_page: 'Every Page as Separate PDF (ZIP)',
          },
        },
        ranges: {
          label: 'Page Ranges',
          placeholder: '1-2, 3-5',
          hint: 'Use commas for ranges or single pages (e.g. 1-2, 3-5, 7).',
        },
      },
    },
    'protect-pdf': {
      title: 'Protect PDF',
      description: 'Secure a PDF with AES-256 password encryption.',
      actionLabel: 'Protect & Save',
      params: {
        user_password: {
          label: 'Open Password',
          placeholder: 'Enter a strong password',
        },
        confirm_password: {
          label: 'Confirm Open Password',
          placeholder: 'Re-enter the open password',
        },
        owner_password: {
          label: 'Owner Password (optional)',
          placeholder: 'Uses open password if left blank',
          hint: 'Optional separate password required to change print or copy permissions.',
        },
        allow_print: {
          label: 'Allow printing',
        },
        allow_copy: {
          label: 'Allow copying text and images',
        },
      },
    },
    'unlock-pdf': {
      title: 'Unlock PDF',
      description: 'Remove password protection from a PDF whose password you know.',
      actionLabel: 'Unlock & Save',
      params: {
        password: {
          label: 'Current PDF Password',
          placeholder: 'Enter the PDF password',
        },
      },
    },
    'redact-pdf': {
      title: 'Redact PDF',
      description: 'Permanently remove sensitive text or specified coordinate areas.',
      actionLabel: 'Redact & Save',
      params: {
        keywords: {
          label: 'Keywords to Redact',
          placeholder: 'CONFIDENTIAL, SSN, name@example.com',
          hint: 'Separate with commas or new lines. Matching text is permanently removed.',
        },
        areas: {
          label: 'Area Coordinates JSON (optional)',
          placeholder: '[{"page":1,"x0":0.1,"y0":0.1,"x1":0.5,"y1":0.2}]',
          hint: 'page: 1 = page 1, 0 = all pages. Coordinates can be 0–1 ratios or PDF points (pt).',
        },
        case_sensitive: {
          label: 'Case-sensitive search',
        },
      },
    },
    'organize-pdf': {
      title: 'Organize Pages',
      description: 'Preview PDF pages to drag-and-drop reorder, rotate, or delete them.',
      actionLabel: 'Apply & Save',
    },
    'sign-pdf': {
      title: 'Sign PDF',
      description: 'Draw a signature or upload a PNG and place it visually on the page.',
      actionLabel: 'Sign & Save',
    },
    'clean-metadata-pdf': {
      title: 'Clean Metadata',
      description: 'Remove author, software, dates, and hidden XMP metadata in one click.',
      actionLabel: 'Clean & Save',
    },
    'watermark-pdf': {
      title: 'Add Watermark',
      description: 'Apply a translucent text watermark (DRAFT, CONFIDENTIAL, etc.) or tile grid.',
      actionLabel: 'Add Watermark & Save',
      params: {
        text: {
          label: 'Watermark Text',
          placeholder: 'CONFIDENTIAL',
          hint: 'Full Unicode characters supported.',
        },
        position: {
          label: 'Position',
          options: {
            center: 'Center (Diagonal)',
            tile: 'Tile Across Page (3×3)',
            'top-left': 'Top Left',
            'top-right': 'Top Right',
            'bottom-left': 'Bottom Left',
            'bottom-right': 'Bottom Right',
          },
        },
        opacity: {
          label: 'Opacity (0.05–1.0)',
          hint: '0.15–0.30 is ideal for subtle readability.',
        },
        font_size: {
          label: 'Font Size (pt)',
        },
        angle: {
          label: 'Angle (°)',
          hint: 'Use 0 for horizontal or 45 for diagonal.',
        },
        color: {
          label: 'Color (Hex)',
          placeholder: '#64748b',
        },
        pages: {
          label: 'Pages',
          placeholder: 'all',
          hint: 'Leave as "all" for every page, or enter e.g. 1, 3-5.',
        },
      },
    },
    'page-numbers-pdf': {
      title: 'Add Page Numbers',
      description: 'Stamp customizable page numbers in the header or footer of your PDF.',
      actionLabel: 'Number & Save',
      params: {
        position: {
          label: 'Position',
          options: {
            'bottom-center': 'Bottom Center',
            'bottom-right': 'Bottom Right',
            'bottom-left': 'Bottom Left',
            'top-center': 'Top Center',
            'top-right': 'Top Right',
            'top-left': 'Top Left',
          },
        },
        format_template: {
          label: 'Format Template',
          placeholder: 'Page {n} / {total}',
          hint: '{n} = current page, {total} = total pages.',
        },
        start_number: {
          label: 'Starting Number',
        },
        font_size: {
          label: 'Font Size (pt)',
        },
        margin: {
          label: 'Margin (pt)',
        },
        color: {
          label: 'Color (Hex)',
          placeholder: '#334155',
        },
        pages: {
          label: 'Pages',
          placeholder: 'all',
          hint: 'Leave as "all" for every page, or enter e.g. 2-10.',
        },
      },
    },
    'general-converter': {
      title: 'PDF Converter',
      description: 'Convert many formats to PDF, or convert PDF files to other formats.',
      actionLabel: 'Convert & Save',
      params: {
        target_format: {
          label: 'Target Format',
          hint: 'Available output formats automatically filter based on your source file.',
          options: {
            pdf: 'PDF',
            docx: 'Word (DOCX) — when source is PDF',
            xlsx: 'Excel (XLSX) — when source is PDF',
            pptx: 'PowerPoint (PPTX) — when source is PDF',
            jpg: 'JPG — when source is PDF',
            png: 'PNG — when source is PDF',
            pdfa: 'PDF/A — when source is PDF',
          },
        },
      },
    },
    'compress-pdf': {
      title: 'Compress PDF',
      description: 'Reduce PDF file size using your selected quality profile.',
      actionLabel: 'Compress & Save',
      params: {
        level: {
          label: 'Compression Level',
          options: {
            low: 'Low Quality (Smallest File)',
            medium: 'Medium Quality (Balanced)',
            high: 'High Quality (Light Compression)',
          },
        },
      },
    },
    'delete-pages': {
      title: 'Delete PDF Pages',
      description: 'Remove specified pages or page ranges from a PDF document.',
      actionLabel: 'Delete Pages & Save',
      params: {
        pages: {
          label: 'Pages to Delete',
          placeholder: '2, 4-6',
          hint: 'Enter page numbers separated by commas or ranges to remove.',
        },
      },
    },
    'rotate-pdf': {
      title: 'Rotate PDF',
      description: 'Rotate all or selected pages by 90°, 180°, or 270°.',
      actionLabel: 'Rotate & Save',
      params: {
        angle: {
          label: 'Rotation Angle',
          options: {
            '90': '90° Clockwise',
            '180': '180° Flip',
            '270': '270° Counter-clockwise',
          },
        },
        pages: {
          label: 'Pages to Rotate',
          placeholder: 'all',
          hint: 'Leave as "all" for every page, or enter e.g. 1, 3-5.',
        },
      },
    },
    'flatten-pdf': {
      title: 'Flatten PDF',
      description: 'Permanently bake form fields and annotations into page content.',
      actionLabel: 'Flatten & Save',
      params: {
        mode: {
          label: 'Flatten Mode',
          hint: 'Use Form & Annotation mode to keep text selectable and searchable.',
          options: {
            annotations: 'Flatten Forms & Annotations (Keep Text)',
            raster: 'Full-Page Raster Flatten (Image Only)',
          },
        },
        dpi: {
          label: 'Raster Resolution (DPI)',
          hint: '150 DPI is crisp for most docs; use 300 DPI for print.',
        },
      },
    },
    'repair-pdf': {
      title: 'Repair PDF',
      description: 'Analyze and rebuild corrupted or malformed PDF structures.',
      actionLabel: 'Repair & Save',
    },
    'print-ready-pdf': {
      title: 'Print-Ready PDF',
      description: 'Prepare PDFs for press with font subsetting, flattening, and color space.',
      actionLabel: 'Prepare & Save',
      params: {
        color_space: {
          label: 'Color Space',
          hint: 'Choose CMYK (requires Ghostscript) for offset printing, or RGB for digital output.',
          options: {
            rgb: 'RGB (Digital)',
            cmyk: 'CMYK (Press — via Ghostscript)',
            gray: 'Grayscale (Black & White)',
          },
        },
        dpi: {
          label: 'Print Resolution (DPI)',
          hint: '300 DPI is recommended for professional printing.',
        },
      },
    },
  },
  updater: {
    title: 'Application Updates',
    currentVersion: 'Current version: v{version}',
    close: 'Close updates dialog',
    privacyNote:
      'Privacy-first: Doxweld never connects to the internet unless you click Check or enable the toggle below.',
    autoCheckLabel: 'Check for updates on startup',
    autoCheckHint: 'When enabled, only the latest GitHub Releases version tag is queried.',
    notConfigured:
      'No GitHub update repository is configured in this build. Enable via official release build or DOXWELD_UPDATE_REPO.',
    checkNow: 'Check for Updates',
    checking: 'Checking...',
    checkFailed: 'Failed to check for updates.',
    upToDate: 'Doxweld is up to date (v{version}).',
    newVersionTitle: 'New version available: v{version}',
    viewRelease: 'Release Page',
    downloading: 'Downloading: {downloaded} / {total}',
    downloadingShort: 'Downloading...',
    verifying: 'Verifying SHA-256 checksum...',
    downloadAndVerify: 'Download & Verify',
    downloadFailed: 'Failed to download update.',
    verifiedReady: 'Installer downloaded and verified with SHA-256.',
    manualDownloadHint:
      'No auto-install package or SHA256SUMS.txt was found for this release. Download it manually from the release page.',
    installAndRestart: 'Install & Restart',
    launching: 'Launching installer...',
    installFailed: 'Failed to launch installer.',
  },
}
