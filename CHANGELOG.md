# Değişiklik Günlüğü

## [1.0.4]

- Bozuk veya boş PDF yüklendiğinde `? sayfa` yerine açıklayıcı hasarlı dosya uyarısı gösterilmesi sağlandı.
- Tüm dönüştürme ve PDF işleme uç noktalarında bozuk PDF ve görsel hataları temiz HTTP 400 mesajlarına dönüştürüldü; hata metinlerindeki yerel dosya yolları gizlendi.
- Uzun hata ve durum mesajlarında pencere içi yatay kaydırma taşması giderildi.

## [1.0.3]

- Güvenlik sertleştirmeleri yapıldı (yerel port ve istek doğrulama, Ghostscript `-dSAFER`, HTML/CSS dış kaynak temizleme, sıkıştırma ve arşiv sınırları, güncelleyici URL doğrulaması).
- Döndürülmüş PDF'lerde sansür, imza, filigran ve sayfa numarası hizalama hataları ile arayüzdeki durum/yarış sorunları giderildi.
- İşlem uç noktaları iş parçacığı havuzuna alındı, gereksiz dosya yeniden açmaları kaldırıldı ve ağır arayüz bileşenleri gecikmeli yüklemeye geçirildi.

## [1.0.2]

- Windows derleme ortamındaki UTF-8 çıktı kodlama hatası giderildi.

## [1.0.1]

- Arayüz sade, masaüstü odaklı düz tasarımla yenilendi.

## [1.0.0]

- İlk kararlı sürüm yayınlandı: 36 araçlı çevrimdışı Windows masaüstü PDF stüdyosu, AGPL-3.0 lisansı ve TR/EN dil desteği.
