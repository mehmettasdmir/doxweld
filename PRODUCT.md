# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
Günlük ofis çalışanları, öğrenciler ve gizlilik odaklı bireysel kullanıcılar. İnternet bağlantısı, hesap açma, reklam veya abonelik gerektirmeden belgelerini kendi bilgisayarlarında hızlı ve güvenilir biçimde dönüştürmek, düzenlemek ve korumak isterler.

## Product Purpose
Doxweld, 5 kategorideki 36 PDF aracını tek bir ücretsiz ve çevrimdışı masaüstü uygulamasında birleştirerek günlük belge iş akışlarını bulut hizmetlerine bağımlı olmadan tamamlamayı sağlar. Başarı; kullanıcının dosyasını saniyeler içinde seçip doğru aracı bulması, eksiksiz yerel dönüştürme alması ve eksik bir sistem motoru olduğunda net bilgi görmesidir.

## Positioning
Tüm işlemlerin kullanıcının kendi cihazında yürütüldüğü, dosyaların hiçbir dış sunucuya yüklenmediği, reklamsız, kullanım limitsiz ve MIT lisanslı açık kaynak masaüstü PDF stüdyosu.

## Operating Context
- Şu anki dağıtım: Windows x64 kurulum sihirbazı (`dist/Doxweld-Setup-1.0.0.exe`, `51.84 MB`, Inno Setup 6.7.3) ve taşınabilir sürüm (`dist/Doxweld-Windows-x64.zip`).
- Planlanan platform genişlemesi: İleride macOS ve Linux desteği.
- Dönüştürme ortamı: **33 / 36 araç** ek kurulum olmadan doğrudan çevrimdışı çalışır (`LibreOffice → MS Office COM → Gelişmiş Yerleşik Python`); sistemde kuruluysa yerel LibreOffice (`soffice`) ve Ghostscript (`gs`) otomatik algılanır.
- Dil ortamı: Türkçe (`tr-TR`) ve İngilizce (`en`) tam eşitlikte (`464` anahtar) desteklenir.

## Capabilities and Constraints
- **5 kategori / 36 araç:** Office'ten PDF'ye (6), Diğerleri PDF'ye (6), PDF'den Dönüştürün (7), Düzen ve Güvenlik (8: görsel sayfa düzenleme, çizerek/PNG imzalama, metadata temizleme dahil) ve PDF Araçları (9: filigran ve sayfa numarası dahil).
- **Görsel masaüstü deneyimi:** **Obsidian Precision Press** koyu / açık (**Daylight Paper**) çift tema, **Doxweld Forge** marka amblemi, matris/kart görünüm değiştirici, görsel sayfa önizleme ve fareyle çizerek sansürleme, Windows sağ tık *"Doxweld ile Aç"* entegrasyonu ve gizlilik dostu GitHub Releases güncelleyicisi.
- **Yardımcı masaüstü yetenekleri:** PDF ön inceleme (sayfa sayısı, boyut, başlık, şifre durumu), sürükle-bırak dosya yönlendirme, token korumalı doğrudan yerel kaydetme penceresi ve son işlemler geçmişi.
- **Teknik kısıtlar:** 200 MB dosya yükleme sınırı; şifreli PDF'lerde kilit açma gerektiğine dair açık uyarı; `.pub`/`.pages`/`.dwg` gibi tescilli formatlar ve Office/EPS dönüştürme için yerel LibreOffice/Ghostscript bağımlılığı.
- **Açık / henüz karar verilmemiş konular:** İngilizce (`en`) arayüz ve mesaj çevirilerinin uygulanması; macOS/Linux paketleme akışı (CI/CD ve yerel kaydetme/font yolları); gerçek tescilli `.pub`, `.pages` ve `.dwg` örnek dosyalarıyla görsel doğrulama; `pdf2docx` entegrasyonu (şimdilik yerleşik PyMuPDF + `python-docx` motoru kullanılıyor).

## Brand Commitments
- **Ürün adı:** Doxweld
- **Lisans:** MIT (ücretsiz, açık kaynak)
- **Mevcut varlıklar:** `assets/doxweld.ico`, `frontend/public/favicon.svg`, `frontend/src/components/ToolIcon.jsx`
- **Dil tonu:** Kısa, net, teknik jargonla boğmayan ve gizlilik güveni veren yönlendirici mesajlar.

## Evidence on Hand
- Çalışan kaynak kod ve derleme araçları: `start.py`, `build_app.py`, `Doxweld.spec`, `dist/Doxweld.exe`, `dist/Doxweld-Windows-x64.zip`.
- Otomatik doğrulama: `backend/tests/` altında 48 test (birim + regresyon + gerçek LibreOffice/Ghostscript/PDF-A/Türkçe canlı testler).
- Proje belgeleri: `README.md`, `TODO.md`, `RUN_SUMMARY.md`.
- Mevcut olmayan (uydurulmaması gereken) kanıtlar: gerçek kullanıcı yorumları, harici kıyaslama puanları, indirme istatistikleri, basın/referans içerikleri ve tescilli `.pub`/`.pages`/`.dwg` örnek dosyaları.

## Product Principles
- **Önce gizlilik ve çevrimdışılık:** Kullanıcı belgeleri hiçbir koşulda cihaz dışına çıkmaz; ağ gerektiren bir akış varsayılan olamaz.
- **Sıfır sürtünme:** Reklam, hesap, kota veya kurulum engeli olmadan dosya bırakıp sonucu doğrudan yerel diske kaydetmek temel akıştır.
- **Dürüst yetenek ve şeffaf uyarı:** Eksik dış motor (LibreOffice/Ghostscript), şifreli PDF veya geri dönüş (fallback) kullanıldığında kullanıcı net biçimde bilgilendirilir; sessiz kalite kaybı gizlenmez.
- **Çift dilli ve çoklu platforma hazır:** Arayüz, doğrulama mesajları ve belgeler Türkçe ile İngilizce arasında eşit kalitede tutulur; mimari macOS ve Linux paketlemesini engellemeyecek şekilde sade kalır.
- **Açık kaynak güveni:** Kod yapısı modüler, tekrarlanabilir ve dış denetime açık tutulur.

## Accessibility & Inclusion
- Klavye ile tam kullanılabilirlik (`Ctrl+K` arama, `Esc` kapatma, odak yönetimi ve etiketli kontroller).
- Türkçe (`tr-TR`) ve İngilizce (`en`) dillerinin eşit kalite ve doğru büyük/küçük harf davranışıyla desteklenmesi.
