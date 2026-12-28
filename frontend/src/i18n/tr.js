export default {
  meta: {
    locale: 'tr-TR',
    appName: 'Doxweld',
    tagline: 'Masaüstü Stüdyo',
  },
  sidebar: {
    refreshTitle: 'Motor durumunu yenile',
    langSwitchLabel: 'Arayüz dilini değiştir',
    allTools: 'Tüm Araçlar',
    categories: 'Kategoriler',
    quickAccess: 'Hızlı Erişim',
    localEngine: 'Yerel Motor',
    active: 'Aktif',
    error: 'Hata',
    starting: 'Açılıyor',
    missing: 'Eksik',
    ready: 'Hazır',
    shortEngine: 'Motor',
    offlineNote: '%100 Çevrimdışı · Dosyalar bu cihazda kalır',
    checkUpdates: 'Güncellemeleri Kontrol Et',
    updateReady: 'Yeni Güncelleme Mevcut',
    themeDark: 'Koyu',
    themeLight: 'Açık',
    toggleTheme: 'Temayı değiştir',
    statusTitle: 'Motor durumu',
    langTr: 'Türkçe',
    langEn: 'English',
  },
  commandBar: {
    allToolsTitle: 'Tüm Araçlar',
    searchResultsTitle: '"{query}" için sonuçlar',
    searchResultsCount: '{count} araç eşleşti',
    searchingAllCategories: 'Tüm kategorilerde aranıyor',
    checkingEngines: 'Yerel araç motorları kontrol ediliyor...',
    readyCount: '{ready} / {total} araç çevrimdışı kullanıma hazır',
    searchPlaceholder: 'Araç veya format ara...',
    searchAriaLabel: 'Araç veya format ara',
    clearSearch: 'Aramayı temizle',
    selectFile: 'Dosya Seç',
    viewSwitchLabel: 'Görünüm düzenini değiştir',
    viewMatrix: 'Kategori matrisi görünümü',
    viewCards: 'Detaylı kart görünümü',
  },
  banner: {
    title: 'İsteğe bağlı sistem araçları eksik (temel Python PDF araçları çevrimdışı çalışmaya devam eder)',
    dismiss: 'Uyarıyı gizle',
    libreofficeWarning:
      'LibreOffice (soffice) bulunamadı: modern Office/OpenOffice dosyaları (.docx, .xlsx, .pptx, .odt, .ods, .odp) MS Office veya yerleşik Python motoruyla dönüştürülür; Publisher, iWork, DWG ve eski (.doc, .xls, .ppt) dosyaları için LibreOffice gereklidir.',
    ghostscriptWarning:
      'Ghostscript (gs) bulunamadı: EPS→PDF için zorunludur; PDF/A, sıkıştırma, onarım ve CMYK baskı işlemlerinde yerleşik Python motoru yedek olarak kullanılır.',
  },
  errors: {
    localEngineDown:
      'Yerel işlem motoru yanıt vermiyor ({detail}). Uygulamayı yeniden başlatın veya motor durumunu yenileyin.',
    localEngineUnreachable:
      'Yerel işlem motoruna ulaşılamadı. Uygulamayı yeniden başlatın veya motor durumunu yenileyin.',
    timeout:
      'İşlem zaman aşımına uğradı. Daha küçük bir dosya ile tekrar deneyin.',
    failedHttp: 'İşlem başarısız oldu (HTTP {status})',
    saveFailedHttp: 'Dosya kaydedilemedi (HTTP {status})',
    saveFailed: 'Dosya kaydedilirken bir hata oluştu.',
    unexpected: 'Beklenmeyen bir hata oluştu.',
    cancelled: 'İşlem iptal edildi.',
  },
  progress: {
    starting: 'Başlatılıyor...',
    preparing: 'Dosya yerel olarak hazırlanıyor...',
    processing: 'İşlem yürütülüyor...',
    processingElapsed: 'İşlem yürütülüyor... ({seconds} sn)',
    saving: 'Kaydediliyor...',
    done: 'Tamamlandı!',
  },
  engines: {
    offline: 'Çevrimdışı',
    offlinePython: 'Çevrimdışı Python Motoru',
    libreoffice: 'LibreOffice',
    libreofficeRequired: 'LibreOffice Gerekli',
    msOffice: 'MS Office',
    officeFallback: 'Çevrimdışı (Python)',
    ghostscript: 'Ghostscript',
    ghostscriptRequired: 'Ghostscript Gerekli',
    ghostscriptPlusPython: 'Ghostscript {version} + Python',
    dxfAndDwgReady: 'Python (DXF) + LibreOffice (DWG)',
    dxfOfflineDwgOptional: 'DXF çevrimdışı · DWG için LibreOffice',
  },
  grid: {
    empty: 'Arama ölçütünüzle eşleşen araç bulunamadı.',
  },
  deck: {
    supported: 'Desteklenen:',
    fileDetected: 'Dosya Algılandı — Uygun Araçlar',
    fileReadyHint: 'Seçtiğiniz araca otomatik aktarılır',
    selectedFileLabel: 'Seçili dosya',
    compatibleCount: '{count} uyumlu araç',
    clearFile: 'Seçili dosyayı temizle',
    clear: 'Temizle',
    noMatch: 'Bu dosya uzantısı için doğrudan eşleşen bir araç bulunamadı.',
    dropTitle: 'Akıllı Dosya Bırakma',
    dropSubtitle:
      'Tek veya çoklu dosya bırakın — PDF dosyaları Birleştir, görseller PDF\'ye dönüştür aracında otomatik açılır.',
    dropCta: 'Dosya Ekle',
    inspectorTitle: 'Araç Önizleme',
    inspectorIdle:
      'Bir aracın üzerine gelin veya odaklanın — desteklenen formatlar ve kullanılacak motor burada görünür.',
    recentTitle: 'Son İşlemler',
    recentEmpty:
      'Henüz tamamlanan işlem yok. Bir araç seçip dosyanızı işlediğinizde son kayıtlar burada listelenir.',
    step1: 'Sol menüden kategori veya matristen araç seçin',
    step2: 'PDF bilgisini ve işlem ayarlarını kontrol edin',
    step3: 'Çıktı boyutunu görüp doğrudan diske kaydedin',
  },
  overlay: {
    title: 'Dosyayı Bırakın',
    subtitle: 'Uyumlu araçları görmek için bırakın.',
  },
  dropzone: {
    promptMultiple: 'Dosyaları sürükleyip bırakın veya seçin',
    promptSingle: 'Dosyayı sürükleyip bırakın veya seçin',
    allFiles: 'Tüm dosyalar',
    maxLabel: 'Maks. {max} MB',
    showAllFormats: 'Tümünü gör ({count})',
    hideFormats: 'Daralt',
    formatGroups: {
      pdf: 'PDF',
      office: 'Office / Belge',
      image: 'Görsel',
      other: 'Web / CAD / e-Kitap / Tıbbi',
    },
    rejectedFormat: 'Desteklenmeyen dosya atlandı: {files}',
    rejectedSize: '{max} MB sınırını aşan dosya atlandı: {files}',
    totalCount: '{count} dosya · {size} / {max} MB',
    clearAll: 'Tümünü Temizle',
    changeFile: 'Değiştir',
    moveUp: 'Yukarı taşı',
    moveDown: 'Aşağı taşı',
    remove: 'Kaldır',
    moveUpAria: '{name} dosyasını yukarı taşı',
    moveDownAria: '{name} dosyasını aşağı taşı',
    removeAria: '{name} dosyasını kaldır',
  },
  params: {
    showPassword: 'Şifreyi göster',
    hidePassword: 'Şifreyi gizle',
    advancedAreas: 'Gelişmiş: Sayfa Alanı Koordinatları',
  },
  modal: {
    close: 'Kapat',
    cancel: 'İptal Et',
    processing: 'İşleniyor...',
    saveCopy: 'Farklı Kaydet',
    saving: 'Kaydediliyor...',
    missingRequiredTitle: '{label} kurulu değil',
    missingRequiredBody:
      'Bu aracı çalıştırmak için sisteminize {label} yükleyin, ardından motor durumunu yenileyin.',
    recheckEngines: 'Motorları Yeniden Kontrol Et',
    missingOptionalNote:
      '{label} kurulu değil; yerleşik çevrimdışı Python motoru kullanılacaktır.',
    missingOptionalOfficeNote:
      'LibreOffice ve MS Office bulunamadı; modern formatlar (.docx, .xlsx, .pptx, .odt, .ods, .odp, .csv, .txt, .rtf) yerleşik çevrimdışı Python motoruyla dönüştürülür. Eski ikili formatlar (.doc, .xls, .ppt) için LibreOffice veya MS Office gerekir.',
    inspecting: 'PDF yapısı okunuyor...',
    inspectError:
      'PDF yapısı okunamadı — dosya hasarlıysa PDF\'yi Onar aracını deneyebilirsiniz.',
    encryptedUnlockReady: 'Şifreli PDF algılandı — kilit açmaya hazır',
    encryptedBlocked: 'Şifreli PDF algılandı — önce kilidi açın',
    pageCount: '{count} sayfa',
    openInUnlock: 'PDF Kilidini Aç\'ta Aç',
    zeroRedactTitle: 'Uyarı: Eşleşme bulunamadı ({filename})',
    zeroRedactBody:
      'Belgede aranan metin veya alanla eşleşme olmadı (0 alan sansürlendi). Dosyayı paylaşmadan önce kelimeleri veya koordinatları kontrol edin.',
    sizeLabel: 'Boyut: {summary}',
    savedTo: 'Kaydedildi: {path}',
    saveCancelled:
      'Kaydetme iptal edildi; "Farklı Kaydet" ile yeniden kaydedebilirsiniz.',
    redactedCount: 'Sansürlenen alan sayısı: {count}',
    cleanedMetaCount: 'Temizlenen metadata alanı sayısı: {count}',
    metadataPreviewTitle: 'Algılanan Metadata',
    metadataClean: 'Belgede metadata veya XMP verisi bulunmadı.',
    metadataXmpPresent: 'XMP XML verisi mevcut',
  },
  validation: {
    minFiles: 'Lütfen en az {min} dosya seçin.',
    htmlRequired: 'Bir HTML dosyası seçin veya HTML içeriği girin.',
    requiredField: '"{label}" alanı zorunludur.',
    passwordMismatch: 'Şifreler eşleşmiyor.',
    invalidNumber: 'Geçerli bir sayı girin.',
    minNumber: 'En az {min} olmalıdır.',
    maxNumber: 'En fazla {max} olmalıdır.',
    pageRequired: 'Sayfa aralığı belirtilmelidir.',
    invalidPageRange: 'Geçersiz sayfa aralığı: {token}',
    invalidPageOrder: 'Geçersiz sayfa sırası: {token}',
    pageOutOfBounds: 'Sayfa numarası belge sınırını (1-{max}) aşıyor: {token}',
    pageMinOne: 'Sayfa numarası 1 veya daha büyük olmalıdır: {token}',
    invalidPageToken: 'Geçersiz sayfa ifadesi: {token}',
    pageEmpty: 'En az bir geçerli sayfa belirtilmelidir.',
    cannotDeleteAllPages:
      'Belgedeki tüm sayfalar silinemez. En az bir sayfa kalmalıdır.',
    redactMissing:
      'Sansürlenecek en az bir kelime veya gelişmiş bölümde alan koordinatı girin.',
    areasInvalidJson: 'Alan koordinatları geçerli JSON formatında olmalıdır.',
    areasNotArray: 'En az bir alan nesnesi içeren JSON dizisi girilmelidir.',
    areasItemObject:
      'Her alan bir JSON nesnesi ({page, x0, y0, x1, y1}) olmalıdır.',
    areasInvalidPage:
      'Her alanın "page" değeri 0 (tümü) veya pozitif bir sayfa numarası olmalıdır.',
    areasInvalidCoord: 'Her alanda "{key}" sayısal koordinatı bulunmalıdır.',
    organizeEmpty: 'Düzenleme planında en az bir sayfa kalmalıdır.',
    signRequired: 'Lütfen bir imza çizin veya PNG/görsel dosyası yükleyin.',
  },
  fieldLabels: {
    user_password: 'Açılış Şifresi',
    owner_password: 'Yönetici Şifresi',
    password: 'PDF Şifresi',
    pages: 'Sayfalar',
    ranges: 'Sayfa Aralıkları',
    dpi: 'Çözünürlük (DPI)',
    quality: 'Kalite',
    angle: 'Döndürme Açısı',
    file: 'Dosya',
    files: 'Dosyalar',
    areas: 'Alan Koordinatları',
    keywords: 'Anahtar Kelimeler',
    html_content: 'HTML İçeriği',
    plan: 'Sayfa Planı',
    signature: 'İmza Görseli',
    text: 'Filigran Metni',
    opacity: 'Saydamlık',
    font_size: 'Yazı Boyutu',
    color: 'Renk',
    margin: 'Kenar Boşluğu',
    start_number: 'Başlangıç Numarası',
    format_template: 'Biçim Şablonu',
  },
  visual: {
    previewFailed: 'PDF önizlemesi yüklenemedi.',
    loadingThumbnails: 'Sayfa önizlemeleri hazırlanıyor...',
    loadingPage: 'Sayfa yükleniyor...',
    organizeHeader: '{active} / {total} sayfa korunuyor (sürükle-bırak ile sıralayın)',
    selectHeader: '{count} / {total} sayfa seçildi (tıklayarak seçin)',
    selectAll: 'Tümünü Seç',
    clearSelection: 'Temizle',
    resetOrder: 'Sıfırla',
    pageLabel: 'S. {page}',
    moveLeft: 'Sola taşı',
    moveRight: 'Sağa taşı',
    rotate90: '90° döndür',
    removePage: 'Sayfayı kaldır',
    restorePage: 'Sayfayı geri al',
    loadMore: 'Daha fazla yükle ({shown} / {total})',
    redactHint: 'Sayfa üzerinde fareyle sürükleyerek sansür kutusu çizin ({count} kutu)',
    clearPage: 'Sayfayı Temizle',
    clearAllBoxes: 'Tüm Kutuları Sil',
    prevPage: 'Önceki sayfa',
    nextPage: 'Sonraki sayfa',
    removeBox: 'Kutuyu kaldır',
    drawSignature: 'İmza Çiz',
    uploadSignature: 'Görsel Yükle',
    clearPad: 'Temizle',
    pickSignatureImage: 'PNG / JPG imza görseli seçin',
    applyAllPages: 'Tüm sayfalara uygula',
    sigSize: 'Boyut',
    placeSignatureHint: 'İmzayı yerleştirmek veya taşımak için sayfa üzerine tıklayıp sürükleyin.',
  },
  categories: {
    'office-to-pdf': {
      title: "Office'ten PDF'ye",
      shortTitle: "Office'ten PDF'ye",
    },
    'other-to-pdf': {
      title: "Diğerleri PDF'ye",
      shortTitle: "Diğerleri PDF'ye",
    },
    'pdf-to-other': {
      title: "PDF'den Dönüştür",
      shortTitle: "PDF'den Dönüştür",
    },
    'organize-security': {
      title: 'Düzen ve Güvenlik',
      shortTitle: 'Düzen ve Güvenlik',
    },
    'pdf-tools': {
      title: 'PDF Araçları',
      shortTitle: 'PDF Araçları',
    },
  },
  tools: {
    'word-to-pdf': {
      title: "Word'den PDF'ye",
      description: 'DOC, DOCX, RTF ve TXT belgelerini PDF formatına dönüştürün.',
      actionLabel: 'Dönüştür ve Kaydet',
    },
    'excel-to-pdf': {
      title: "Excel'den PDF'ye",
      description: 'XLS, XLSX ve CSV tablolarını PDF dosyasına dönüştürün.',
      actionLabel: 'Dönüştür ve Kaydet',
    },
    'ppt-to-pdf': {
      title: "PowerPoint'ten PDF'ye",
      description: 'PPT ve PPTX sunumlarını PDF formatına dönüştürün.',
      actionLabel: 'Dönüştür ve Kaydet',
    },
    'openoffice-to-pdf': {
      title: "OpenOffice'ten PDF'ye",
      description: 'ODT, ODS, ODP ve ODG belgelerini PDF formatına dönüştürün.',
      actionLabel: 'Dönüştür ve Kaydet',
    },
    'publisher-to-pdf': {
      title: "Publisher'dan PDF'ye",
      description: 'Microsoft Publisher (.pub) dosyalarını PDF formatına dönüştürün.',
      actionLabel: 'Dönüştür ve Kaydet',
    },
    'iwork-to-pdf': {
      title: "iWork'ten PDF'ye",
      description: 'Apple Pages, Numbers ve Keynote dosyalarını PDF formatına dönüştürün.',
      actionLabel: 'Dönüştür ve Kaydet',
    },
    'html-to-pdf': {
      title: "HTML'den PDF'ye",
      description: 'HTML dosyalarını veya ham HTML kodunu A4 PDF belgesine dönüştürün.',
      actionLabel: 'Dönüştür ve Kaydet',
      params: {
        html_content: {
          label: 'HTML İçeriği',
          placeholder: '<h1>Merhaba Doxweld</h1><p>Buraya HTML yapıştırabilirsiniz.</p>',
          hint: 'Dosya seçmezseniz bu alandaki HTML kodu PDF olarak oluşturulur.',
        },
      },
    },
    'image-to-pdf': {
      title: "Görselden PDF'ye",
      description: 'PNG, JPG, WebP, BMP ve TIFF görsellerini tek PDF dosyasında birleştirin.',
      actionLabel: 'PDF Oluştur ve Kaydet',
      params: {
        page_size: {
          label: 'Sayfa Boyutu',
          options: {
            fit: 'Görsel Boyutuna Sığdır',
            a4: 'A4 (210 × 297 mm)',
            letter: 'Letter (8.5 × 11 in)',
          },
        },
      },
    },
    'autocad-to-pdf': {
      title: "AutoCAD'den PDF'ye",
      description: 'DXF çizimlerini çevrimdışı PDF yapın (DWG için LibreOffice gerekir).',
      actionLabel: 'Dönüştür ve Kaydet',
    },
    'ebook-to-pdf': {
      title: "eBooks'tan PDF'ye",
      description: 'EPUB e-kitap dosyalarını okunabilir A4 PDF belgesine dönüştürün.',
      actionLabel: 'Dönüştür ve Kaydet',
    },
    'dicom-to-pdf': {
      title: "DICOM'dan PDF'ye",
      description: 'Tıbbi DICOM (.dcm) görüntülerini üst verileriyle PDF raporuna dönüştürün.',
      actionLabel: 'Dönüştür ve Kaydet',
    },
    'eps-to-pdf': {
      title: "EPS'den PDF'ye",
      description: 'PostScript / EPS vektör dosyalarını PDF formatına dönüştürün.',
      actionLabel: 'Dönüştür ve Kaydet',
    },
    'pdf-to-word': {
      title: "PDF'den Word'e",
      description: 'PDF belgesini düzenlenebilir DOCX dosyasına dönüştürün.',
      actionLabel: 'Dönüştür ve Kaydet',
    },
    'pdf-to-excel': {
      title: "PDF'den Excel'e",
      description: 'PDF tablolarını ve metin satırlarını XLSX çalışma kitabına aktarın.',
      actionLabel: 'Dönüştür ve Kaydet',
    },
    'pdf-to-ppt': {
      title: "PDF'den PowerPoint'e",
      description: 'Her PDF sayfasını konuşmacı notlarıyla PPTX slaytlarına dönüştürün.',
      actionLabel: 'Dönüştür ve Kaydet',
      params: {
        dpi: {
          label: 'Slayt Çözünürlüğü (DPI)',
          hint: '150 DPI ekran sunumları için dengelidir; yüksek değerler dosya boyutunu büyütür.',
        },
      },
    },
    'pdf-to-jpg': {
      title: "PDF'den JPG'ye",
      description: 'PDF sayfalarını yüksek kaliteli JPG görsellerine (çok sayfada ZIP) dönüştürün.',
      actionLabel: 'Dönüştür ve Kaydet',
      params: {
        dpi: {
          label: 'Çözünürlük (DPI)',
          hint: '72 ekran, 150 genel kullanım, 300 baskı kalitesi içindir.',
        },
        quality: {
          label: 'JPEG Kalitesi (20-100)',
          hint: '85 değeri kalite ve dosya boyutu arasında en iyi dengeyi sunar.',
        },
      },
    },
    'pdf-to-png': {
      title: "PDF'den PNG'ye",
      description: 'PDF sayfalarını kayıpsız PNG görsellerine (çok sayfada ZIP) dönüştürün.',
      actionLabel: 'Dönüştür ve Kaydet',
      params: {
        dpi: {
          label: 'Çözünürlük (DPI)',
          hint: '72 ekran, 150 genel kullanım, 300 keskin metin/grafik içindir.',
        },
      },
    },
    'extract-images': {
      title: 'PDF Görüntülerini Çıkar',
      description: 'PDF içindeki tüm gömülü görselleri orijinal kalitede ZIP olarak kaydedin.',
      actionLabel: 'Görselleri Çıkar ve Kaydet',
    },
    'pdf-to-pdfa': {
      title: "PDF'den PDF/A'ya",
      description: 'Uzun süreli arşivleme için PDF/A standardına dönüştürün.',
      actionLabel: 'PDF/A Oluştur ve Kaydet',
      params: {
        conformance: {
          label: 'PDF/A Standardı',
          hint: 'Çoğu kurumsal arşiv için PDF/A-2b önerilir; ek dosya gerektiriyorsa 3b seçin.',
          options: {
            '1b': 'PDF/A-1b (En geniş uyumluluk)',
            '2b': 'PDF/A-2b (Önerilen)',
            '3b': 'PDF/A-3b (Ek dosya destekli)',
          },
        },
      },
    },
    'merge-pdf': {
      title: 'PDF Birleştir',
      description: 'Birden fazla PDF dosyasını seçtiğiniz sırada tek bir belgede birleştirin.',
      actionLabel: 'Birleştir ve Kaydet',
    },
    'split-pdf': {
      title: "PDF'yi Böl",
      description: 'PDF belgesini sayfa aralıklarına göre veya tek tek sayfalara ayırın.',
      actionLabel: 'Böl ve Kaydet',
      params: {
        mode: {
          label: 'Bölme Modu',
          options: {
            ranges: 'Sayfa Aralıklarına Göre',
            every_page: 'Her Sayfayı Ayrı PDF Yap (ZIP)',
          },
        },
        ranges: {
          label: 'Sayfa Aralıkları',
          placeholder: '1-2, 3-5',
          hint: 'Virgülle ayırarak aralık veya tek sayfa yazın (ör: 1-2, 3-5, 7).',
        },
      },
    },
    'protect-pdf': {
      title: "PDF'yi Koru",
      description: 'PDF belgesini AES-256 şifreleme ile parola korumalı hale getirin.',
      actionLabel: 'Şifrele ve Kaydet',
      params: {
        user_password: {
          label: 'Açılış Şifresi',
          placeholder: 'Güçlü bir şifre girin',
        },
        confirm_password: {
          label: 'Açılış Şifresini Doğrula',
          placeholder: 'Açılış şifresini tekrar girin',
        },
        owner_password: {
          label: 'Yönetici Şifresi (isteğe bağlı)',
          placeholder: 'Boş bırakılırsa açılış şifresi kullanılır',
          hint: 'Yazdırma ve kopyalama kısıtlarını değiştirmek için ayrı bir yönetici parolası belirleyebilirsiniz.',
        },
        allow_print: {
          label: 'Yazdırmaya izin ver',
        },
        allow_copy: {
          label: 'Metin ve görsel kopyalamaya izin ver',
        },
      },
    },
    'unlock-pdf': {
      title: 'PDF Kilidini Aç',
      description: 'Şifresini bildiğiniz PDF dosyasının parola korumasını kaldırın.',
      actionLabel: 'Kilidi Aç ve Kaydet',
      params: {
        password: {
          label: 'Mevcut PDF Şifresi',
          placeholder: 'PDF şifresini girin',
        },
      },
    },
    'redact-pdf': {
      title: "PDF'yi Sansürle",
      description: 'Hassas metinleri veya belirtilen koordinat alanlarını kalıcı olarak silin.',
      actionLabel: 'Kalıcı Sansürle ve Kaydet',
      params: {
        keywords: {
          label: 'Sansürlenecek Kelimeler',
          placeholder: 'GİZLİ, TC Kimlik No, örnek@alan.com',
          hint: 'Virgülle veya yeni satırla ayırın. Eşleşen metinler PDF içinden kalıcı olarak kazınır.',
        },
        areas: {
          label: 'Alan Koordinatları JSON (isteğe bağlı)',
          placeholder: '[{"page":1,"x0":0.1,"y0":0.1,"x1":0.5,"y1":0.2}]',
          hint: 'page: 1 = 1. sayfa, 0 = tüm sayfalar. Koordinatlar 0–1 oran veya PDF noktası (pt) olabilir.',
        },
        case_sensitive: {
          label: 'Büyük/küçük harfe duyarlı ara',
        },
      },
    },
    'organize-pdf': {
      title: 'Sayfaları Düzenle',
      description: 'PDF sayfalarını önizleyerek sürükle-bırak ile sıralayın, döndürün veya silin.',
      actionLabel: 'Düzenle ve Kaydet',
    },
    'sign-pdf': {
      title: "PDF'yi İmzala",
      description: 'Fareyle çizdiğiniz veya PNG olarak yüklediğiniz imzayı sayfa üzerine yerleştirin.',
      actionLabel: 'İmzala ve Kaydet',
    },
    'clean-metadata-pdf': {
      title: 'Metadata Temizle',
      description: 'Yazar, yazılım adı, tarih ve gizli XMP verilerini tek tıkla silin.',
      actionLabel: 'Metadata Temizle ve Kaydet',
    },
    'watermark-pdf': {
      title: 'Filigran Ekle',
      description: 'Belgeye şeffaf metin filigranı (GİZLİ, TASLAK vb.) veya döşeme ekleyin.',
      actionLabel: 'Filigran Ekle ve Kaydet',
      params: {
        text: {
          label: 'Filigran Metni',
          placeholder: 'GİZLİ',
          hint: 'Türkçe karakterler desteklenir.',
        },
        position: {
          label: 'Konum',
          options: {
            center: 'Orta (Çapraz)',
            tile: 'Tüm Sayfaya Döşe (3×3)',
            'top-left': 'Sol Üst',
            'top-right': 'Sağ Üst',
            'bottom-left': 'Sol Alt',
            'bottom-right': 'Sağ Alt',
          },
        },
        opacity: {
          label: 'Saydamlık (0.05–1.0)',
          hint: 'Okunabilirlik için 0.15–0.30 arası idealdir.',
        },
        font_size: {
          label: 'Yazı Boyutu (pt)',
        },
        angle: {
          label: 'Açı (°)',
          hint: 'Yatay için 0, çapraz için 45 girin.',
        },
        color: {
          label: 'Renk (Hex)',
          placeholder: '#64748b',
        },
        pages: {
          label: 'Sayfalar',
          placeholder: 'all',
          hint: 'Tüm sayfalar için "all" bırakın veya ör: 1, 3-5 yazın.',
        },
      },
    },
    'page-numbers-pdf': {
      title: 'Sayfa Numarası Ekle',
      description: 'PDF sayfalarının alt veya üst bölümüne özelleştirilebilir sayfa numarası ekleyin.',
      actionLabel: 'Numaralandır ve Kaydet',
      params: {
        position: {
          label: 'Konum',
          options: {
            'bottom-center': 'Alt Orta',
            'bottom-right': 'Alt Sağ',
            'bottom-left': 'Alt Sol',
            'top-center': 'Üst Orta',
            'top-right': 'Üst Sağ',
            'top-left': 'Üst Sol',
          },
        },
        format_template: {
          label: 'Biçim Şablonu',
          placeholder: 'Sayfa {n} / {total}',
          hint: '{n} = geçerli sayfa, {total} = toplam sayfa sayısı.',
        },
        start_number: {
          label: 'Başlangıç Numarası',
        },
        font_size: {
          label: 'Yazı Boyutu (pt)',
        },
        margin: {
          label: 'Kenar Boşluğu (pt)',
        },
        color: {
          label: 'Renk (Hex)',
          placeholder: '#334155',
        },
        pages: {
          label: 'Sayfalar',
          placeholder: 'all',
          hint: 'Tüm sayfalar için "all" bırakın veya ör: 2-10 yazın.',
        },
      },
    },
    'general-converter': {
      title: 'PDF Dönüştürücü',
      description: 'Birçok formatı PDF veya PDF dosyalarını farklı formatlara dönüştürün.',
      actionLabel: 'Dönüştür ve Kaydet',
      params: {
        target_format: {
          label: 'Hedef Format',
          hint: 'Seçilen kaynak dosyaya göre geçerli çıkış formatları otomatik filtrelenir.',
          options: {
            pdf: 'PDF',
            docx: 'Word (DOCX) — kaynak PDF ise',
            xlsx: 'Excel (XLSX) — kaynak PDF ise',
            pptx: 'PowerPoint (PPTX) — kaynak PDF ise',
            jpg: 'JPG — kaynak PDF ise',
            png: 'PNG — kaynak PDF ise',
            pdfa: 'PDF/A — kaynak PDF ise',
          },
        },
      },
    },
    'compress-pdf': {
      title: "PDF'yi Sıkıştır",
      description: 'Dosya boyutunu seçtiğiniz kalite profiline göre küçültün.',
      actionLabel: 'Sıkıştır ve Kaydet',
      params: {
        level: {
          label: 'Sıkıştırma Seviyesi',
          options: {
            low: 'Düşük Kalite (En Küçük Boyut)',
            medium: 'Orta Kalite (Dengeli)',
            high: 'Yüksek Kalite (Hafif Sıkıştırma)',
          },
        },
      },
    },
    'delete-pages': {
      title: 'PDF Sayfalarını Sil',
      description: 'Belirttiğiniz sayfaları veya sayfa aralıklarını PDF belgesinden kaldırın.',
      actionLabel: 'Sayfaları Sil ve Kaydet',
      params: {
        pages: {
          label: 'Silinecek Sayfalar',
          placeholder: '2, 4-6',
          hint: 'Belgeden kaldırılacak sayfa numaralarını virgülle veya aralıkla yazın.',
        },
      },
    },
    'rotate-pdf': {
      title: "PDF'yi Döndür",
      description: 'Tüm sayfaları veya seçili sayfaları 90°, 180° ya da 270° döndürün.',
      actionLabel: 'Döndür ve Kaydet',
      params: {
        angle: {
          label: 'Döndürme Açısı',
          options: {
            '90': '90° Saat Yönünde',
            '180': '180° Ters Çevir',
            '270': '270° Saat Yönünün Tersi',
          },
        },
        pages: {
          label: 'Uygulanacak Sayfalar',
          placeholder: 'all',
          hint: 'Tüm sayfalar için "all" bırakın veya ör: 1, 3-5 yazın.',
        },
      },
    },
    'flatten-pdf': {
      title: "PDF'yi Düzleştir",
      description: 'Form alanlarını ve açıklamaları kalıcı olarak sayfa içine gömün.',
      actionLabel: 'Düzleştir ve Kaydet',
      params: {
        mode: {
          label: 'Düzleştirme Modu',
          hint: 'Metin araması ve seçimi korunsun istiyorsanız Form & Açıklama modunu seçin.',
          options: {
            annotations: 'Form & Açıklama Düzleştir (Metin Korunur)',
            raster: 'Tam Sayfa Raster Düzleştir (Salt Görsel)',
          },
        },
        dpi: {
          label: 'Raster Çözünürlüğü (DPI)',
          hint: '150 DPI çoğu belge için nettir; baskı için 300 DPI kullanabilirsiniz.',
        },
      },
    },
    'repair-pdf': {
      title: "PDF'yi Onar",
      description: 'Bozuk veya hatalı yapıdaki PDF dosyalarını analiz edip yeniden oluşturun.',
      actionLabel: 'Onar ve Kaydet',
    },
    'print-ready-pdf': {
      title: 'Yazdırmaya Hazır PDF',
      description: 'Font alt kümeleme, düzleştirme ve renk uzayı ayarıyla baskıya hazırlayın.',
      actionLabel: 'Baskıya Hazırla ve Kaydet',
      params: {
        color_space: {
          label: 'Renk Uzayı',
          hint: 'Ofset/matbaa baskısı için CMYK (Ghostscript gerektirir), dijital ekran için RGB seçin.',
          options: {
            rgb: 'RGB (Dijital Baskı)',
            cmyk: 'CMYK (Matbaa — Ghostscript ile)',
            gray: 'Gri Tonlama (Siyah/Beyaz)',
          },
        },
        dpi: {
          label: 'Baskı Çözünürlüğü (DPI)',
          hint: 'Profesyonel baskı için 300 DPI önerilir.',
        },
      },
    },
  },
  updater: {
    title: 'Uygulama Güncellemeleri',
    currentVersion: 'Mevcut sürüm: v{version}',
    close: 'Güncelleme penceresini kapat',
    privacyNote:
      'Gizlilik öncelikli: Doxweld siz tıklamadıkça veya aşağıdaki ayarı açmadıkça internete bağlanmaz.',
    autoCheckLabel: 'Açılışta güncelleme kontrolü',
    autoCheckHint: 'Etkinleştirildiğinde yalnızca GitHub Releases sürüm numarası sorgulanır.',
    notConfigured:
      'Bu derlemede bir GitHub güncelleme deposu tanımlanmamış. Resmi sürüm kurucusu veya DOXWELD_UPDATE_REPO değişkeniyle etkinleşir.',
    checkNow: 'Güncellemeleri Kontrol Et',
    checking: 'Kontrol ediliyor...',
    checkFailed: 'Güncelleme kontrolü başarısız oldu.',
    upToDate: 'Doxweld güncel (v{version}).',
    newVersionTitle: 'Yeni sürüm hazır: v{version}',
    viewRelease: 'Sürüm Notları',
    downloading: 'İndiriliyor: {downloaded} / {total}',
    downloadingShort: 'İndiriliyor...',
    verifying: 'SHA-256 bütünlüğü doğrulanıyor...',
    downloadAndVerify: 'İndir ve Doğrula',
    downloadFailed: 'Güncelleme indirilemedi.',
    verifiedReady: 'Kurulum dosyası indirildi ve SHA-256 ile doğrulandı.',
    manualDownloadHint:
      'Bu sürüm için otomatik kurulum paketi veya SHA256SUMS.txt bulunamadı. Sürüm sayfasından manuel indirebilirsiniz.',
    installAndRestart: 'Kur ve Yeniden Başlat',
    launching: 'Kurucu başlatılıyor...',
    installFailed: 'Kurulum başlatılamadı.',
  },
}
