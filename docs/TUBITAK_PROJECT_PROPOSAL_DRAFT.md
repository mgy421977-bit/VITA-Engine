# TÜBİTAK Proje Önerisi — Çalışma Taslağı

**Proje adı:** VITA-Engine: İzlenebilir, Belirsizlik Farkındalıklı Enerji Ön Fizibilite ve Teklif Karar Destek Platformu  
**Başvuru sahibi:** Vitavolt Global Enerji Üretim Ltd. Şti. — şirket unvanı ve uygunluk PRODİS kayıtlarıyla teyit edilecek  
**Program hedefi:** İlk değerlendirme için 1507-KOBİ Ar-Ge Başlangıç Destek Programı 2026/2; alternatif olarak 1501 2026/2. Nihai seçim, çağrı metni ve kuruluş uygunluğu doğrulandıktan sonra yapılacaktır.  
**Belge durumu:** Başvuru ön taslağı; henüz gönderime hazır nihai form değildir.

## 1. Kısa proje özeti

VITA-Engine, güneş enerjisi ve batarya depolama projelerinin ön fizibilite ve teklif hazırlama sürecini daha izlenebilir, tekrarlanabilir ve denetlenebilir hâle getirmeyi amaçlayan bir mühendislik karar destek yazılımıdır. Proje kapsamında teknik ürün kataloğu, ticari fiyat kataloğu, üretim ve tüketim senaryoları, ön BOM, basit finansal göstergeler ve insan mühendislik onayı tek bir kontrollü akışta birleştirilecektir.

Temel Ar-Ge problemi, farklı veri kaynakları ve varsayımlarla hazırlanan ön fizibilite çalışmalarında ürün seçimi, üretim tahmini, maliyet ve geri ödeme hesabı arasında oluşabilen tutarsızlıkların otomatik olarak tespit edilmesi ve kritik veri eksik olduğunda sistemin kesin veya ticari olarak onaylanmış sonuç üretmemesidir.

Çıktı, mühendisin yerine karar veren otonom bir sistem değil; kaynak verisini, hesaplama sürümünü, varsayımları, uyarıları ve insan onayını kaydeden bir karar destek prototipi olacaktır.

## 2. Problem ve ihtiyaç

EPC firmaları ve enerji danışmanları ön fizibilite hazırlarken ürün teknik özellikleri, fiyatlar, çatı/saha girdileri, üretim tahmini ve müşteri tüketim verilerini farklı dosya ve araçlarda birleştirebilir. Bu süreçte:
- ürün kataloğu ve satın alma fiyatı birbirinden kopabilir;
- varsayılan üretim değeri sahaya özgü üretim tahmini gibi algılanabilir;
- yatırım maliyeti veya tarife girdisi olmadan geri ödeme süresi üretilebilir;
- BOM miktarları mühendislik keşfi yapılmadan kesin kabul edilebilir;
- veri kaynağı, hesaplama varsayımı ve revizyon geçmişi yeterince görünür olmayabilir.

Bu sorunların sıklığı ve mali etkisi başvuru öncesinde müşteri görüşmeleri ve gerçek projeler üzerinden ölçülmelidir. Yukarıdaki maddeler mevcut ürün tasarımından türetilen problem hipotezleridir; henüz bağımsız pazar araştırması sonucu olarak sunulmamalıdır.

## 3. Ar-Ge sorusu ve teknik belirsizlik

**Ar-Ge sorusu:** Ürün kataloğuna bağlı deterministik hesaplama, açık varsayım yönetimi, sonuç sonrası tutarlılık kontrolleri ve zorunlu insan incelemesi birlikte kullanıldığında, ön fizibilite ve teklif hazırlama sürecindeki hesaplama tutarsızlıkları ve işlem süresi ölçülebilir biçimde azaltılabilir mi?

Teknik belirsizlikler:
1. Teknik ürün verisi ve ticari fiyatı ayrı tutarken tutarlı ve izlenebilir hesaplama zincirinin kurulması.
2. Eksik/çelişkili girdilerin güvenli biçimde tespiti ve kritik eksiklerde sonucu “ticari onaya hazır” olarak işaretlememe.
3. PV üretim, tüketim, öz tüketim, maliyet ve basit geri ödeme sonuçlarının uzman tarafından doğrulanabilir biçimde sunulması.
4. Daha sonra BESS ön boyutlandırmasının güç, enerji, süre ve çalışma senaryolarıyla aynı doğrulama sözleşmesine eklenmesi.
5. ANNE gibi üst katmanların hesaplama sonucunu değiştirmeden kanıtları, uyarıları ve insan onay akışını orkestre edebilmesi.

## 4. Yenilik ve farklılaşma hipotezi

Projenin iddiası tek başına bir GES hesaplayıcısı veya genel amaçlı yapay zekâ sohbet arayüzü geliştirmek değildir. Önerilen teknik yaklaşım:
- ürün kimliği/teknik özellik ile satın alma fiyatını ayrı veri modellerinde tutmak;
- her sonuçta kullanılan ürün kodlarını, girdileri, varsayımları ve uyarıları göstermek;
- finansal sonuçları ancak gerekli girdiler verildiğinde üretmek;
- kritik tutarsızlıklarda “fail-closed” davranış göstermek;
- öneri üretimi, insan incelemesi ve uygulama yetkisini birbirinden ayırmak;
- hesaplama doğruluğunu uzman referansı ve tekrar üretilebilir test setiyle ölçmek.

Bu farklılaşma hipotezi başvuru öncesinde rakip ürünler, akademik yayınlar ve patent/veri tabanı taramasıyla doğrulanmalıdır. “Piyasada ilk” veya “benzersiz” gibi kanıtsız ifadeler kullanılmamalıdır.

## 5. Teknik yöntem ve mimari

1. **Veri katmanı:** Panel/inverter/BESS teknik kataloğu, fiyat kalemleri, veri kaynağı, tarih, para birimi ve doğrulama durumu.
2. **Hesaplama katmanı:** Girdi doğrulaması; PV üretim ön tahmini; tüketim ve öz tüketim senaryosu; finansal göstergeler; sonraki aşamada BESS ön boyutlandırma.
3. **Sonuç doğrulama katmanı:** Negatif/sonlu olmayan değer, eksik kritik alan, kapasite/üretim tutarsızlığı ve hesaplama çelişkilerinin tespiti.
4. **Kanıt ve iz katmanı:** Hesaplama kimliği, yazılım sürümü, girdi özeti, varsayımlar, uyarılar ve inceleme durumu.
5. **İnsan inceleme katmanı:** Teknik sonuçlar yetkili mühendis tarafından kontrol edilmeden inşaat uygulaması veya kesin teklif olarak sunulmaz.
6. **Arayüz ve teklif katmanı:** Proje özeti, BOM, maliyet kalemleri ve teklif çıktıları; her kalemin kaynağı ve statüsü görünür.

## 6. İş paketleri ve süre

| İş paketi | Aylar | Faaliyet | Kabul kanıtı |
|---|---:|---|---|
| WP1 — İhtiyaç ve referans veri | 1–2 | Kullanıcı görüşmeleri, gereksinim, anonimleştirilmiş proje örnekleri, uzman referans protokolü | Gereksinim dokümanı ve başlangıç ölçümü |
| WP2 — Hesaplama çekirdeği | 2–4 | Girdi doğrulama, birim kontrolleri, üretim/öz tüketim ve finans hesapları | Birim ve sınır testleri; sürümlü hesaplama sonuçları |
| WP3 — Katalogdan BOM/teklife | 3–6 | Ürün-fiyat eşleştirme, maliyet ve satış fiyatı ayrımı, BOM/teklif akışı | Gerçekleştirilmiş test projelerinde maliyet mutabakatı |
| WP4 — Sonuç doğrulama ve izlenebilirlik | 4–7 | Tutarlılık kontrolleri, uyarılar, kaynak/varsayım kaydı | Hata enjeksiyon testleri ve yeniden üretilebilir iz |
| WP5 — BESS ön boyutlandırma | 6–9 | Yük profili, güç/enerji sınırları, çalışma senaryosu ve açık kısıtlar | Uzman referansıyla karşılaştırma raporu |
| WP6 — Pilot ve ticarileşme | 9–12 | Kullanılabilirlik, süre ölçümü, güvenlik/izin incelemesi, pilot ve fiyatlama hipotezi | Pilot raporu, ürün yol haritası ve ticarileşme planı |

Bu süre planı öneridir; seçilen çağrının izin verdiği süre, bütçe ve gider kurallarına göre düzenlenmelidir.

## 7. Ölçülebilir başarı kriterleri

Başlangıç değerleri WP1 sırasında ölçülecektir. Aşağıdaki hedefler henüz gerçekleşmiş sonuçlar değildir:
- İncelenmiş deterministik test setinde kritik hesaplama ve sınır durumlarının tamamının geçmesi.
- Kritik girdi eksikken sistemin yatırım/geri ödeme veya ticari onay sonucunu uydurmaması.
- Her sonuçta kullanılan ürün kodu, varsayım, hesaplama sürümü ve uyarıların izlenebilmesi.
- En az 10 anonimleştirilmiş örnek proje üzerinde VITA çıktılarının yetkili mühendis referansıyla karşılaştırılması; veri yeterliyse yanlılık, MAE ve MAPE raporlanması.
- Aynı proje örneklerinde manuel ve VITA destekli teklif hazırlama süresinin ölçülmesi.
- Hatalı katalog kodu, eski fiyat, eksik tarife, negatif tüketim ve kapasite/üretim tutarsızlığı senaryolarının otomatik regresyon testleriyle sınanması.
- İnsan onayı olmadan inşaat onayı veya kesin mühendislik onayı üretilmemesi.

## 8. Ticarileşme yaklaşımı

İlk hedef müşteri hipotezleri: GES/BESS EPC şirketleri, enerji danışmanları ve sanayi tesislerinin enerji ekipleri. İlk ürün odağı, PV+BESS ön fizibilite ve teklif hazırlama iş akışıdır. Gelir modeli lisans/abonelik, proje bazlı kullanım veya kurumsal lisans olarak test edilebilir; nihai model müşteri görüşmeleri, ödeme isteği ve satış döngüsü verileriyle seçilecektir.

İlk pilotta ölçülecek ticari göstergeler: teklif hazırlama süresi, revizyon sayısı, BOM/fiyat tutarlılığı, kullanıcı kabulü ve müşteri tarafından doğrulanan fayda. Pilot müşteri veya niyet mektubu henüz yoksa varmış gibi gösterilmeyecektir.

## 9. Riskler ve önlemler

- **Yanlış üretim/finans tahmini:** site verisi, varsayım açıklaması, uzman referansı ve ön fizibilite etiketi.
- **Eski fiyat veya ürün verisi:** kaynak, para birimi, geçerlilik tarihi ve güncelleme sahibi.
- **Otomasyonun aşırı yetkilendirilmesi:** hesaplama, öneri, insan onayı ve uygulama yetkisini ayırmak.
- **Kişisel/ticari verinin açığa çıkması:** veri minimizasyonu, erişim kontrolü, anonimleştirme ve saklama politikası.
- **Kapsamın büyümesi:** ilk sürümde tek PV+BESS/teklif akışına odaklanmak.
- **Ticarileşme belirsizliği:** müşteri görüşmeleri ve ölçülebilir pilot olmadan pazar büyüklüğü veya gelir garantisi iddia etmemek.

## 10. Ekip ve bütçe — başvuru öncesi doldurulacak

Aşağıdaki bilgiler mevcut kaynaklarla doğrulanmadığı için tahmin edilerek doldurulmamıştır:
- Proje yürütücüsü ve Ar-Ge personelinin isimleri, görevleri, özgeçmişleri ve adam/ay planı.
- Yazılım, enerji mühendisliği, test/kalite, ürün/ticarileşme sorumluları.
- Üniversite/Ar-Ge kuruluşu veya dış uzman katkısı ve teklifleri.
- Personel, yazılım/lisans, test, danışmanlık ve diğer giderlerin çağrı kurallarına uygun bütçesi.
- Şirketin KOBİ statüsü, kuruluş bilgileri, önceki TÜBİTAK proje sayısı ve PRODİS ön kayıt durumu.
- Fikri mülkiyet sahipliği, bağımlılık lisansları ve varsa üçüncü taraf kod/veri kullanım izinleri.

## 11. Başvuru öncesi kanıt listesi

- Seçilen çağrının güncel çağrı metnine uygunluk kontrolü.
- Problem ve müşteri görüşmesi kayıtları.
- Rakip/önceki teknik çalışma ve patent taraması.
- Uzman tarafından gözden geçirilmiş teknik benchmark seti ve test raporu.
- İş paketi bazında adam/ay, kilometre taşı, risk ve bütçe.
- Pilot planı veya varsa gerçek müşteri niyet yazısı.
- Ticarileşme ve satış kanalı planı.
- Veri güvenliği, gizlilik, açık kaynak lisansları ve fikri mülkiyet açıklaması.

## 12. Resmî çağrı kontrol bağlantıları

- 1507 2026/2: https://tubitak.gov.tr/tr/destekler/destek/sanayi/ulusal-destek-programlari/cagri-1507-kobi-ar-ge-baslangic-destek-programi-2026-yili-2-cagrisi-acildi
- 1501 2026/2: https://tubitak.gov.tr/tr/duyuru/1501-sanayi-ar-ge-destek-programi-ve-1507-kobi-ar-ge-baslangic-destek-programi-2026-yili-2-cagrilari-acildi
- BiGG Yatırım 1812: https://tubitak.gov.tr/tr/destekler/destek/sanayi/ulusal-destek-programlari/cagri-bigg-yatirim-programi-2026-2-cagrisi-acildi

**Dürüstlük notu:** Bu taslak, mevcut kodu ve planlanan Ar-Ge çalışmalarını ayırır. Resmî başvuru formu değildir; başvuru sahibi bilgileri, uygunluk, bütçe, ekip, müşteri kanıtı ve çağrıya özgü alanlar tamamlanmadan PRODİS'e gönderilmemelidir.
