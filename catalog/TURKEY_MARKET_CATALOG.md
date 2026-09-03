# Türkiye GES Ürün Kataloğu — VITA Engine

## Kapsam

Bu katalog, VITA Engine'in Türkiye ön fizibilite ve teklif çalışmalarında kullanılmak üzere başlangıç ürün setidir.

### Panel markaları
- CW Enerji
- HT Solar
- Kalyon PV
- Alfa Solar
- Smart Güneş
- TommaTech
- Ankara Solar
- ACS Energy (iç katalog)

### İnverter markaları
- Huawei
- Sungrow
- GoodWe
- Solis
- Deye
- SMA

## Veri ilkeleri

1. Teknik güç ve model bilgisi mümkün olduğunca üretici kaynaklarından alınır.
2. Piyasa aralığı olarak doğrulanan ancak tam model datasheet'i bulunmayan kayıtlar `verification=market_range` olarak işaretlenir.
3. Fiyatlar teknik ürün kataloğundan ayrıdır. Fiyatı doğrulanmamış ürünler için fiyat uydurulmaz.
4. Ticari geliş maliyeti Excel fiyat güncelleme iş akışı üzerinden yönetilir.
5. Bir ürünün aktif/pasif durumu `active` alanıyla kontrol edilir.
6. Her model kaydı mümkün olduğunca `source_url` taşır.

## Doğrulanan başlıca teknik aralıklar

CW Enerji: 510–535 W sınıfı M12 108 hücre, 590–620 W sınıfı M10 144 hücre ve 715–755 W sınıfı M12 132 hücre TOPCon serileri.

HT Solar: Jupiter serisinde 430–450 W sınıfı 108 hücre, 580–600 W sınıfı 144 hücre ve 635–655 W sınıfı 156 hücre TOPCon modelleri.

Kalyon PV: M10Plus-144 TOPCon 570–600 W.

Alfa Solar: A16S144T TOPCon 580–600 W.

Smart Güneş: 450–460 W bifacial half-cut 9BB Mono PERC kayıtları.

GoodWe: C&I ürün ailesinde yaklaşık 50–80 kW, HT 73–120 kW ve GT 100–150 kW sınıfları.

Sungrow: SG125CX-P3 125 kW, SG150CX 150 kW ve SG320/350HX 320/350 kW sınıfları.

SMA: Sunny Highpower PEAK3 SHP 100/150/172/180 kW sınıfları.

Huawei: SUN2000-50KTL-M3, 100KTL-M2, 115KTL-M2 ve 150KTL-MG0 kayıtları.

Solis ve Deye kayıtları Türkiye'deki Solinved ürün kataloğunda listelenen güç sınıflarına göre başlangıç veri setine alınmıştır; exact model datasheet doğrulaması yapıldıkça kayıtlar model kodlarıyla sıkılaştırılmalıdır.

## Kaynaklar

- CW Enerji ürün kataloğu: https://cw-enerji.com/tr/urunler/gunes-paneli
- HT Solar Jupiter: https://htsolar.com.tr/urunler/ht72-18x-nd-double-glass
- HT Solar 635–655 W: https://htsolar.com.tr/urunler/ht78-18x-nd-double-glass
- Kalyon PV datasheet: https://cdn.kalyonpv.com/images/uploads/M10Plus-144-TOPCON-GG-2025-04-2278.pdf
- Alfa Solar A16S144T: https://www.alfasolarenerji.com/urunler/a16s144t-144-hucreli-topcon-paneller/
- Smart Güneş datasheet: https://www.smartsolar.com.tr/pdf/Bifacial-Halfcut-cell-9bb-Panel-450-460.pdf
- GoodWe product catalogue: https://en.goodwe.com/products
- Sungrow string inverter catalogue: https://www.sungrowpower.com/tr/tr/products/string-inverter
- Sungrow SG125CX-P3: https://www.sungrowpower.com/tr/tr/c-i-sgcx-p3
- SMA Sunny Highpower datasheet: https://files.sma.de/downloads/SHP-21-DS-tr-20.pdf
- Huawei SUN2000 service/product references: https://solar.huawei.com/~/media/Solar/attachment/pdf/apac/service/download/huawei_sun2000_inverter_limited_product_support_service_conditions.pdf
- Solinved Türkiye ürün kataloğu: https://solinved.com/urunler/kategori/inverter
