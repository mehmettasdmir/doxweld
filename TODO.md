# Doxweld - Geliştirme Planı

## Proje Klasör Yapısı

```text
convertor/
├── backend/
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   └── external_tools.py
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── health.py
│   │   ├── office_to_pdf.py
│   │   ├── other_to_pdf.py
│   │   ├── pdf_to_other.py
│   │   ├── organize_security.py
│   │   └── pdf_tools.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── office_to_pdf.py
│   │   ├── other_to_pdf.py
│   │   ├── pdf_to_other.py
│   │   ├── organize_security.py
│   │   └── pdf_tools.py
│   ├── tests/
│   │   └── test_health.py
│   ├── main.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── index.css
│   │   └── main.jsx
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── start.py
└── TODO.md
```

## Kapsam: 5 Kategori ve 31 Araç

### 1. Office'ten PDF'ye (6)
- [x] Word'den PDF'ye
- [x] Excel'den PDF'ye
- [x] PowerPoint'ten PDF'ye
- [x] OpenOffice'ten PDF'ye
- [x] Publisher'dan PDF'ye
- [x] iWork'ten PDF'ye

### 2. Diğerleri PDF'ye (6)
- [x] HTML'den PDF'ye
- [x] Görselden PDF'ye
- [x] AutoCAD'den PDF'ye (DXF/DWG)
- [x] eBooks'tan PDF'ye (EPUB)
- [x] DICOM'dan PDF'ye
- [x] EPS'ten PDF'ye

### 3. PDF'den Dönüştürün (7)
- [x] PDF'den Word'e
- [x] PDF'den Excel'e
- [x] PDF'den PowerPoint'e
- [x] PDF'den JPG'ye
- [x] PDF'den PNG'ye
- [x] PDF Görüntülerini Çıkarın (ZIP)
- [x] PDF'den PDF/A'ya

### 4. Düzen ve Güvenlik (5)
- [x] PDF Birleştir
- [x] PDF'yi Böl
- [x] PDF'yi Koru
- [x] PDF Kilidini Aç
- [x] PDF'i Sansürle

### 5. PDF Araçları (7)
- [x] Genel PDF Dönüştürücü
- [x] PDF'yi Sıkıştır
- [x] PDF Sayfalarını Sil
- [x] PDF'yi Döndür
- [x] Düzleştir PDF
- [x] Onarım PDF
- [x] Yazdırmaya Hazır PDF

## Çalışma Fazları

### Faz 1 – İskelet ve Ortam Kontrolü
- [x] `backend` ve `frontend` klasör iskeletinin kurulması
- [x] `backend/requirements.txt` ve `frontend/package.json` dosyalarının oluşturulması
- [x] Dış araçları (`soffice`, `gs`) kontrol eden `/api/health` endpoint'i
- [x] Birim testi ve canlı `/api/health` doğrulaması
- [x] Frontend build doğrulaması

### Faz 2 – Düzen, Güvenlik ve PDF Araçları (Saf Python)
- [x] `organize_security.py` servis ve router (Birleştir, Böl, Koru, Kilit Aç, Sansürle)
- [x] `pdf_tools.py` servis ve router (Sıkıştır, Sayfa Sil, Döndür, Düzleştir, Onar, Yazdırmaya Hazır)
- [x] Birim testleri ile doğrulama

### Faz 3 – PDF'den Dönüştürme ve Diğerleri PDF'ye
- [x] `other_to_pdf.py` servis ve router (HTML, Görsel, AutoCAD, eBook, DICOM, EPS)
- [x] `pdf_to_other.py` servis ve router (Word, Excel, PPT, JPG, PNG, Görüntü Çıkar, PDF/A)
- [x] Birim testleri ile doğrulama

### Faz 4 – Office'ten PDF'ye ve Genel Dönüştürücü
- [x] LibreOffice headless sarmalayıcısı ve `office_to_pdf.py`
- [x] Genel PDF Dönüştürücü modülü
- [x] Doğrulama ve eksik araç uyarı testleri

### Faz 5 – Arayüz (UI) ve Entegrasyon
- [x] Koyu temalı 5 kategorili ana ekran
- [x] Sürükle-bırak dosya yükleme ve ilerleme çubuğu
- [x] Her araç için özel parametre modal/sayfası ve indirme akışı

### Faz 6 – Masaüstü Başlatıcı ve Son Kontrol
- [x] Tek komutla başlatıcı (`start.py` / PyWebView)
- [x] Build ve konsol hatalarının temizlenmesi
- [x] Son `TODO.md` güncellemesi

### Faz 7 – Bağımsız `.exe` Paketleme ve GitHub Yayın Hazırlığı
- [x] Windows masaüstü sertleştirmesi (`CREATE_NO_WINDOW`, `soffice.com` sürüm okuma, `pymupdf`, yerel Kaydetme penceresi)
- [x] Özel uygulama ikonu (`assets/doxweld.ico`, `frontend/public/favicon.svg`)
- [x] PyInstaller `.exe` derlemesi ve taşınabilir ZIP (`dist/Doxweld-Windows-x64.zip`)
- [x] Derlenmiş `Doxweld.exe --check` doğrulaması
- [x] GitHub dosyaları (`.gitignore`, `LICENSE`, `README.md`, `.github/workflows/release-windows.yml`)
- [x] `Doxweld` yeniden adlandırması ve `.exe` boyut optimizasyonu (`122.2 MB → 69.4 MB`)
- [x] 3 katmanlı Office motoru (`LibreOffice → MS Office COM → Yerleşik Python`, `28/31` araç dış kurulum olmadan aktif)

### Faz 8 – Kurulum Sihirbazı, Gelişmiş Yerleşik Motor ve Güncelleme Sistemi
- [x] **Yerleşik Python Office motoru iyileştirmesi (`+0 MB`):** `.docx` gömülü görseller/renk/hizalama/listeler, `.xlsx` birleşik hücre/renk/sütun genişliği/biçimlendirme, `.pptx` slayt görselleri ve gerçek `(x, y, w, h)` koordinat yerleşimi
- [x] **Windows Kurulum Sihirbazı (`Doxweld-Setup.exe`):** PyInstaller `--onedir` + Inno Setup (`installer/Doxweld.iss`, `LZMA2` `51.84 MB`, <1 sn açılış), Türkçe + İngilizce kurulum arayüzü, kullanıcı klasörüne kurulum (`%LOCALAPPDATA%\Programs\Doxweld`), Masaüstü/Başlat kısayolları ve temiz Uninstaller
- [x] **Sihirbazda isteğe bağlı motor kutucukları:** Ghostscript (EPS, ISO PDF/A, CMYK, güçlü sıkıştırma) ve LibreOffice (Publisher, iWork, DWG, eski `.doc/.xls/.ppt`) isteğe bağlı sessiz kurulum bileşenleri (`winget` ile)
- [x] **Gizlilik dostu güncelleme sistemi (GitHub Releases):** Sidebar'da manuel *"Güncellemeleri Kontrol Et"* (ve varsayılan kapalı açılış kontrolü ayarı), GitHub `releases/latest` semantik sürüm kontrolü, `SHA256SUMS.txt` doğrulamalı uygulama içi indirme ve Inno Setup `/SILENT /CLOSEAPPLICATIONS /RESTARTAPPLICATIONS` ile ayar/geçmiş kaybı olmadan otomatik güncelleme
- [x] **GitHub Actions CI güncellemesi:** `v*` tag pushlandığında `Doxweld-Setup-<version>.exe`, `Doxweld-Windows-x64.zip` ve `SHA256SUMS.txt` üretip GitHub Releases'e yükleme (`DOXWELD_UPDATE_REPO: ${{ github.repository }}`)

### Faz 9 – Altın Paket: Görsel Düzenleyiciler, 5 Yeni Araç ve Windows Entegrasyonu (`36` Araç)
- [x] **Görsel Sayfa Düzenleyici (`PdfThumbnailGrid` + `organize-pdf`):** *Sayfaları Düzenle* aracında sürükle-bırak sıralama, sayfa döndürme/silme/geri alma; *Sayfa Sil*, *Döndür* ve *Böl* araçlarında tıklayarak görsel seçim
- [x] **Fareyle Çizerek Görsel Sansürleme (`VisualRedactCanvas`):** Sayfa üzerinde fareyle kutu çizerek kalıcı sansürleme (mevcut `areas` JSON ile tam senkron)
- [x] **PDF İmzalama (`sign-pdf` + `VisualSignCanvas`), Filigran (`watermark-pdf`), Sayfa Numarası (`page-numbers-pdf`) ve Metadata Temizleme (`clean-metadata-pdf`)**
- [x] **Windows Sağ Tık Menüsü & Dosya Argümanı:** `installer/Doxweld.iss` içinde isteğe bağlı *"Doxweld ile Aç"* (HKCU, yönetici izni gerektirmez), `start.py` dosya argümanı ve tek kullanımlık token kuyruğu (`/api/desktop/launch-files`)
- [x] **Paket Boyutu Temizliği:** `pymupdf/mupdf-devel` ve `pywebview-android.jar` elendi (`150.26 MB → 143.82 MB` açılmış, `52.37 MB → 51.84 MB` kurucu; `pywebview`'in import sırasında kontrol ettiği `win-arm64`/`win-x86` klasörleri korundu)
