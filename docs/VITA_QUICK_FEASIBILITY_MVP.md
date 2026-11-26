# VITA Quick Feasibility 1.0 — MVP sınırı

**Durum:** Geliştirme prototipi; üretim onayı, mühendislik sertifikası veya bankable teklif değildir.

## Amaç
Vitavolt EPC satış sürecinde çatı GES için hızlı, katalog temelli ve denetlenebilir ön değerlendirme. İlk akış: girdiler → katalog panel/inverter → yıllık üretim ön tahmini → gösterge BOM → uyarılar ve insan mühendislik incelemesi.

## Dahil
- Açık özgül üretim varsayımıyla GES kapasitesi ve yıllık üretim.
- Katalogda bulunan ve aktif panel/inverter doğrulaması.
- Negatif, NaN, sonsuz ve hatalı girdilerin reddi.
- Tahmini olduğu açıkça belirtilen ön BOM.
- Yatırım maliyeti yalnızca capex girdisi varsa.
- Tasarruf/geri ödeme yalnızca tarife ve açık öz tüketim girdisi birlikte varsa.
- CO₂ yalnızca açıkça sağlanan uygulanabilir emisyon faktörüyle.
- PRELIMINARY_ESTIMATE statüsü ve zorunlu mühendislik incelemesi.

## Hariç / güvenlik sınırları
- Yıllık üretim ve tüketimin minimumunu gerçek öz tüketim saymak yasak; saatlik çakışmayı kanıtlamaz.
- Varsayılan/kaynağı belirsiz emisyon faktörü yok.
- Eksik girdilerden capex, tarife, tasarruf veya geri ödeme üretmek yok.
- Ön BOM uygulama/imalat projesi değildir.
- SKDM/CBAM uygunluk motoru, BESS optimizasyonu veya canlı ANNE entegrasyonu değildir.

## Kabul kapısı
1. Birim ve sınır testleri geçer.
2. Eksik finans/CO₂ girdileri null kalır.
3. Saatlik örtüşme girdisi yoksa tasarruf/geri ödeme null kalır.
4. Fiziksel üst sınırı aşan öz tüketim reddedilir.
5. Bulunmayan/pasif ürün reddedilir.
6. Gerçek saha verisi ve bağımsız mühendis karşılaştırması olmadan kesinlik iddiası kullanılmaz.

## Sonraki aşama
Saatlik tüketim ve PV üretim profili, gölgeleme/yön/eğim, statik ve elektrik altyapısı, fiyat kaynağı/tarihi, kanıt kaydı ve rapor. BESS, SKDM/CBAM ve ANNE ayrı test kapılarıyla ele alınır.
