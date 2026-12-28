# Doxweld

Tamamen çevrimdışı (offline) çalışan, 5 kategori ve **36 araçtan** oluşan modern masaüstü PDF stüdyosu. Dosyalarınız bilgisayarınızdan hiçbir dış sunucuya gönderilmez.

## Özellikler

- **Office'ten PDF'ye:** Word, Excel, PowerPoint, OpenOffice, Publisher, iWork
- **Diğerleri PDF'ye:** HTML, Görsel, AutoCAD (DXF/DWG), eBooks (EPUB), DICOM, EPS
- **PDF'den Dönüştürün:** Word, Excel, PowerPoint, JPG, PNG, PDF Görüntülerini Çıkarın (ZIP), PDF/A
- **Düzen ve Güvenlik:** PDF Birleştir, Böl, Koru (AES-256), Kilidini Aç, **Görsel Sansürle** (fareyle kutu çizme), **Sayfaları Düzenle** (sürükle-bırak önizleme), **PDF İmzala** (çizim / PNG), **Metadata Temizle**
- **PDF Araçları:** Genel PDF Dönüştürücü, Sıkıştır, Sayfaları Sil, Döndür, Düzleştir, Onar, Yazdırmaya Hazır PDF, **Filigran Ekle**, **Sayfa Numarası Ekle**
- **Windows Entegrasyonu:** İsteğe bağlı sağ tık *"Doxweld ile Aç"* menüsü ve doğrudan dosya argümanı desteği

## Kullanım (Son Kullanıcı — Windows)

### Kurulum Sihirbazı (Önerilen)
1. GitHub **Releases** sayfasından `Doxweld-Setup-1.0.0.exe` dosyasını indirin.
2. Kurulum dilini (Türkçe / English) seçin; isteğe bağlı olarak **Ghostscript** veya **LibreOffice** bileşenlerini işaretleyebilirsiniz (`winget` ile sessiz kurulur).
3. Uygulama kullanıcı klasörüne (`%LOCALAPPDATA%\Programs\Doxweld`) kurulur ve Başlat/Masaüstü kısayolları oluşturulur.

### Taşınabilir (Kurulumsuz) Sürüm
1. GitHub **Releases** sayfasından `Doxweld-Windows-x64.zip` dosyasını indirin.
2. ZIP arşivindeki `Doxweld.exe` dosyasını çıkarıp çift tıklayın.

### İsteğe Bağlı Sistem Araçları
**36 aracın 33'ü** ek kurulum olmadan doğrudan çalışır (modern Office/OpenOffice dosyaları `.docx`, `.xlsx`, `.pptx`, `.odt`, `.ods`, `.odp`, `.csv`, `.txt`, `.rtf` gelişmiş yerleşik çevrimdışı Python motoruyla görseller, renkler, tablolar ve slayt koordinatları korunarak dönüştürülür; sistemde MS Office varsa otomatik olarak COM ile kullanılır). Aşağıdaki araçlar yüklendiğinde Doxweld bunları otomatik algılar:

- **LibreOffice:** Publisher (`.pub`), iWork (`.pages`/`.numbers`/`.key`), AutoCAD `.dwg` ve eski ikili (`.doc`, `.xls`, `.ppt`) dosyaları ile tam sadakatli Office dönüşümleri için.
- **Ghostscript:** EPS dönüştürme ve gelişmiş PDF/A, sıkıştırma, onarım, CMYK yazdırma profilleri için.

### Uygulama İçi Güncellemeler (Gizlilik Dostu)
Doxweld varsayılan olarak internete bağlanmaz. Sol menüdeki **Güncellemeleri Kontrol Et** düğmesine tıkladığınızda (veya açılış kontrolü ayarını kendiniz açtığınızda) GitHub Releases sürüm etiketi sorgulanır, yeni sürüm `SHA256SUMS.txt` ile doğrulanarak indirilir ve sessiz kurulumla güncellenir.

## Geliştirici Kurulumu

### Gereksinimler
- Python 3.11+ (3.13 ile doğrulandı)
- Node.js 20+
- Inno Setup 6 (isteğe bağlı, `Doxweld-Setup-*.exe` üretimi için)

### Kaynak Koddan Çalıştırma
```powershell
python -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
npm.cmd --prefix frontend install
npm.cmd --prefix frontend run build
backend\.venv\Scripts\python.exe start.py
```

### Windows Kurulum Sihirbazı ve Taşınabilir ZIP Derleme
```powershell
backend\.venv\Scripts\python.exe -m pip install pyinstaller
backend\.venv\Scripts\python.exe build_app.py --mode onedir
backend\.venv\Scripts\python.exe build_app.py --mode all --repo kullanici/doxweld
```
Çıktılar:
- `dist\Doxweld\Doxweld.exe` (`--onedir`, hızlı açılış)
- `dist\Doxweld-Setup-1.0.0.exe` (Inno Setup kurulum sihirbazı, `51.84 MB`)
- `dist\Doxweld-Windows-x64.zip` (tek dosya taşınabilir arşiv, `68.91 MB`)
- `dist\SHA256SUMS.txt`

## GitHub Release Yayınlama

`v*` formatında bir etiket (tag) pushlandığında GitHub Actions otomatik olarak Inno Setup kurulum sihirbazını ve taşınabilir ZIP paketini derler, testleri çalıştırır ve `SHA256SUMS.txt` ile birlikte yeni GitHub Release'e yükler:

```powershell
git tag v1.0.0
git push origin v1.0.0
```
