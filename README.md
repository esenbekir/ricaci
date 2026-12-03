# Ricaci

Erişilebilirlik dilekçesi oluşturucu. Telefonda birkaç soruya cevap verilir; TS 9111 ve 5378 sayılı Kanun maddeleriyle hazırlanmış dilekçe PDF olarak indirilir veya CİMER'e yapıştırmak için kopyalanır.

## Özellikler
- 5 dilekçe türü: bina/işletme, kaldırım, rampa, otobüs, serbest metin
- Uygulama içi kamera: çekim anındaki tarih, saat ve GPS fotoğrafın üzerine basılır
- Fotoğraf EXIF'inden tarih/saat/konum okuma, konumdan adres doldurma (OpenStreetMap Nominatim)
- 81 il, kuruma göre otomatik alıcı önerisi
- Dilekçelerim: 30 günlük cevap süresi sayacı, tek dokunuşla 3071 md. 7 takip dilekçesi
- Kişisel bilgiler yalnızca cihazda (localStorage) tutulur
- Herkese açık sayaç: her dilekçe ilk PDF/kopyalamada +1 sayılır; sunucuya yalnızca tür ve il gider (`worker/index.js`, D1)

## Yapı
- `src/app.html`: uygulamanın tamamı (şablon metinleri en üstteki `<script id="templates">` JSON bloğunda)
- `src/sw.js`, `src/manifest.webmanifest`, ikonlar: çevrimdışı çalışma ve telefona kurulum
- `src/geo.json`: il/ilçe sınırları (çevrimdışı konum → il/ilçe)
- `build.sh`: `src/` → `public/` (yayınlanan site). Değişiklikten sonra `./build.sh`, sonra commit.
- `worker/index.js`: `/api/count` sayaç uç noktası (GET toplam, POST +1). Diğer her şey statik site.
- `kep/`: kişisel KEP gönderici (ayrı README)

## Yayın (Cloudflare Pages)
Production branch `main`, build command boş, output directory `public`. `main`'e her push otomatik yayınlanır.

## Konum verisi
`geo.json`: il/ilçe sınırları © OpenStreetMap katkıcıları (ODbL), geoBoundaries üzerinden. Yeniden üretmek için: `python tools/build_geo.py adm1.geojson adm2.geojson geo.json`.
