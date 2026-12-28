# Doxweld — Kurulum ve Çalıştırma Özeti

Doxweld'nin tüm 6 fazı (5 kategori, 31 PDF aracı, koyu temalı React masaüstü arayüzü ve tek komutluk başlatıcı) tamamlandı ve doğrulandı.

## Başlatma Komutları

### Tek Komutla Masaüstü Modu (PyWebView + Tarayıcı Yedeği)
```powershell
backend\.venv\Scripts\python.exe start.py
```

### Yalnızca Tarayıcıda Açma
```powershell
backend\.venv\Scripts\python.exe start.py --browser
```

### Hızlı Sistem Doğrulaması
```powershell
backend\.venv\Scripts\python.exe start.py --check
```

### Geliştirme Modu (Backend + Frontend Ayrı)
```powershell
backend\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
npm.cmd --prefix frontend run dev
```

## Araç Durumu (36 Araç)

Tüm **36 PDF aracı** şu anda bilgisayarınızda tamamen çevrimdışı (offline) olarak aktiftir.

- **3 Katmanlı Office Motoru (`LibreOffice → MS Office COM → Yerleşik Python`):** LibreOffice ve MS Office olmadan dahi **33/36 araç** (modern `.docx`, `.xlsx`, `.pptx`, `.odt`, `.ods`, `.odp`, `.csv`, `.txt`, `.rtf` dahil) çevrimdışı çalışır. LibreOffice yalnızca Publisher, iWork, `.dwg` ve eski ikili `.doc/.xls/.ppt` formatları için gereklidir.
- **LibreOffice (`26.8.4.1`, `C:\Program Files\LibreOffice\program\soffice.exe`) — Kurulu ve Aktif:** Tüm Office, OpenOffice, Publisher, iWork ve AutoCAD `.dwg` dönüştürme işlemleri.
- **Ghostscript (`10.08.1`, `C:\Program Files\gs\gs10.08.1\bin\gswin64c.exe`) — Kurulu ve Aktif:** EPS'den PDF'ye; ayrıca PDF/A, Sıkıştır, Onarım ve Yazdırmaya Hazır PDF araçları doğrudan Ghostscript motorunu kullanır.

## Kurulum Sihirbazı ve Dağıtım Paketleri

- **Kurulum sihirbazı (önerilen):** `dist\Doxweld-Setup-1.0.0.exe` (`51.84 MB` — Inno Setup 6.7.3 + `LZMA2/ultra64`, TR/EN arayüz, `%LOCALAPPDATA%\Programs\Doxweld`, isteğe bağlı Ghostscript/LibreOffice `winget` kurulumu, sağ tık *"Doxweld ile Aç"* menüsü, `/SILENT /CLOSEAPPLICATIONS /RESTARTAPPLICATIONS` güncelleme desteği)
- **Hızlı açılışlı klasör derlemesi:** `dist\Doxweld\Doxweld.exe` (`143.82 MB` açılmış — `mupdf-devel` ve `pywebview-android.jar` elendi)
- **Taşınabilir tek dosya / ZIP:** `dist\Doxweld.exe` (`69.44 MB`), `dist\Doxweld-Windows-x64.zip` (`68.91 MB`)
- **Bütünlük doğrulaması:** `dist\SHA256SUMS.txt`
- **Derleme komutları:**
```powershell
backend\.venv\Scripts\python.exe build_app.py --mode onedir
backend\.venv\Scripts\python.exe build_app.py --mode all --repo kullanici/doxweld
```

## Faz 8 Yenilikleri

- **Gelişmiş yerleşik Python Office motoru (`+0 MB`):** Modüler `office_docx_renderer.py` (gömülü görseller, renk/kalın/italik/altı çizili/üstü çizili/vurgu, hizalama, listeler, gölgeli/birleşik hücreli tablolar), `office_xlsx_renderer.py` (birleşik hücreler, dolgu/yazı renkleri, sütun genişlikleri, sayı/tarih biçimlendirme) ve `office_pptx_renderer.py` (gerçek slayt oranı ve `(x, y, w, h)` koordinat yerleşimi, grup şekilleri, görseller, tablolar).
- **Gizlilik dostu güncelleme sistemi:** `backend/services/updater.py`, `backend/routers/updater.py` ve `frontend/src/components/UpdateModal.jsx` (varsayılan kapalı açılış kontrolü, semantik sürüm karşılaştırması, HTTPS GitHub host kısıtı, `SHA256SUMS.txt` doğrulaması ve doğrulama başarısızlığında dosyanın otomatik silinmesi).

## GitHub Yayın Hazırlığı

- `.gitignore` (`assets/release_config.json` dahil), `LICENSE` (MIT), `README.md`, `installer/Doxweld.iss` ve `.github/workflows/release-windows.yml` günceldir.
- Yerel depo `git init` ile başlatıldı; `dist/`, `build/`, `.venv/` ve `node_modules/` dışlandı.
- `v*` etiketi (`git tag v1.0.0 && git push origin v1.0.0`) gönderildiğinde GitHub Actions otomatik olarak `Doxweld-Setup-<version>.exe`, `Doxweld-Windows-x64.zip` ve `SHA256SUMS.txt` dosyalarını üretip `DOXWELD_UPDATE_REPO` bilgisiyle GitHub Releases'e yükler.

## Doğrulama Sonuçları
- **Backend ve canlı motor testleri:** `backend\.venv\Scripts\python.exe -m pytest backend\tests -v` → `64 passed, 1 warning in 38.98s` (Faz 9 önizleme/düzenleme/imza/filigran/sayfa no/metadata/sağ tık kuyruğu, zengin DOCX/XLSX/PPTX fallback, updater semver/SHA-256/install ve tüm canlı LibreOffice/Ghostscript testleri dahil).
- **Frontend derlemesi:** `npm.cmd --prefix frontend run build` → `vite v6.4.6`, hatasız üretildi (`3.12s`, `426.35 kB` JS / `35.95 kB` CSS — semantik çift tema tokenlarıyla CSS `%34` küçüldü).
- **Tasarım & erişilebilirlik denetimi (`DESIGN.md`):** `COMMENT_ISSUES: 0`, `OLD_HEX_HITS: 0`, `DARK_ONLY_CLASS_HITS: 0`, TR/EN `464 / 464` anahtar eşliği, koyu & açık (**Daylight Paper**) temalarda `14 / 14` WCAG AA kontrast (`>= 4.5:1`), WebView2 DOM doğrulamasında yatay taşma yok (`1337 <= 1344`), 36 araç matris/kart görünümü aktif.
- **`--onedir` `.exe` testi:** `dist\Doxweld\Doxweld.exe --check` → `CHECK_EXIT:0`, `{"ok": true, "app": "Doxweld", "version": "1.0.0", "libreoffice": true, "ghostscript": true}`.
- **Gerçek PyWebView GUI testi:** `dist\Doxweld\Doxweld.exe --check-gui` → `GUI_EXIT:0`, `{"ok": true, "title": "Doxweld", "has_save_api": true, "root_html_len": 79906}`.
- **Inno Setup derlemesi:** `installer\Doxweld.iss` (`Inno Setup 6.7.3`) → hatasız derlendi, `dist\Doxweld-Setup-1.0.0.exe` (`51.9 MB`, `SHA256SUMS.txt` güncel).
