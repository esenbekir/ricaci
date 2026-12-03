# Ricaci KEP gönderici

Ricaci'den indirdiğin PDF'leri **tek PIN girişiyle** e-imza kartınla imzalar, her biri için imzalı KEP iletisi hazırlar ve KEP adresinden gönderir. Sadece kişisel kullanım için: kendi kartın, kendi KEP hesabın, kendi bilgisayarın.

## Kurulum (bir kez)
```
cd kep
python -m venv .venv
.venv\Scripts\activate        (Mac/Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy config.example.json config.json   (Mac/Linux: cp)
```
`config.json` içinde doldur:
- `card.pkcs11_lib`: kart sürücüsünün PKCS#11 dosyası (AKİS kartta Windows'ta genelde `C:/Windows/System32/akisp11.dll`)
- `kep.*`: KEP adresin ve sağlayıcının SMTP bilgileri

## Kullanım
1. Ricaci'den PDF'leri indir, bir klasöre koy.
2. Aynı klasöre `jobs.json` yaz (`jobs.example.json` gibi): her PDF için alıcı KEP adresi ve konu.
3. Önce deneme: `python ricaci_kep.py klasor/jobs.json` → `out/` içinde imzalı PDF ve `.eml` iletiler oluşur, hiçbir şey gönderilmez.
4. Gönder: `python ricaci_kep.py klasor/jobs.json --send` → liste gösterilir, `evet` yazınca gönderir.

PIN ve KEP şifresi sadece çalışma süresince bellekte tutulur, hiçbir dosyaya yazılmaz. `config.json` ve `out/` git'e girmez.

## Bilinmeyenler (gerçek kartla denenmedi)
- Bazı nitelikli kartlar her imzada ayrıca PIN ister. Öyleyse ikinci imzada hata görürsün; o durumda script'e imza başına otomatik PIN verme eklenecek.
- KEP sağlayıcısının SMTP ile imzalı ileti kabul edip etmediği sağlayıcıya bağlı. Önce kendine (kendi KEP adresine) tek bir deneme gönder.
