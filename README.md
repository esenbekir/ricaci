# Ricaci

Erişilebilirlik dilekçesi oluşturucu. Telefonda birkaç soruya cevap verilir; TS 9111 ve 5378 sayılı Kanun maddeleriyle hazırlanmış dilekçe PDF olarak indirilir veya CİMER'e yapıştırmak için kopyalanır.

## Özellikler
- 5 dilekçe türü: bina/işletme, kaldırım, rampa, otobüs, serbest metin
- Uygulama içi kamera: çekim anındaki tarih, saat ve GPS fotoğrafın üzerine basılır
- Fotoğraf EXIF'inden tarih/saat/konum okuma, konumdan adres doldurma (OpenStreetMap Nominatim)
- 81 il, kuruma göre otomatik alıcı önerisi
- Dilekçelerim: 30 günlük cevap süresi sayacı, tek dokunuşla 3071 md. 7 takip dilekçesi
- Kişisel bilgiler yalnızca cihazda (localStorage) tutulur, sunucu yok

## Yapı
- `src/app.html`: uygulamanın tamamı (şablon metinleri en üstteki `<script id="templates">` JSON bloğunda)
- `build.sh`: `src/app.html` → `index.html` (GitHub Pages için tam HTML)
- `sw.js`, `manifest.webmanifest`: çevrimdışı çalışma ve telefona kurulum

Şablon değiştirince: `./build.sh`, sonra commit.

## Konum verisi
`geo.json`: il/ilçe sınırları © OpenStreetMap katkıcıları (ODbL), geoBoundaries üzerinden. Yeniden üretmek için: `python tools/build_geo.py adm1.geojson adm2.geojson geo.json`.
