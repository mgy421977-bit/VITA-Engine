# SKDM Core Foundation Design

Bu belge `feature/skdm-core-foundation` geliştirme diliminin sınırlarını ve
gelecek SKDM dilimleri için değişmez güvenlik sözleşmelerini tanımlar.

## Tenant – Company – User – CompanyAccess

- **Tenant**, veri güvenliği ve erişim sınırıdır. Tenant kapsamı dışında örtük
  okuma, güncelleme veya dosya erişimi yoktur.
- **Company**, gerçek tüzel kişiliktir ve `tenant_id` ile sahibine bağlanır.
- **User**, tenant üyeliği (`TenantMembership`) ve tenant rolü üzerinden
  yetkilendirilir.
- **CompanyAccess**, kullanıcının belirli bir firma üzerindeki erişim kapsamını
  ve yetkisini açıkça tanımlar. İlk sürümde kapsam şirket geneli olabilir; ileride
  tesis kapsamına daraltılabilir.
- İlk sürümde firmalar kendi tenant'ı altında sahiplenilir. Danışmanlık,
  danışman kullanıcının aynı tenant içinde birden fazla firmaya açık ve ayrı
  `CompanyAccess` kayıtlarıyla erişmesiyle desteklenir. Tenant izolasyonu
  danışmanlık için aşılmaz.
- Repository metotları tenant kimliğini açık parametre olarak alır ve nesnenin
  tenant kimliğiyle eşleşmesini doğrular.

## Değiştirilemez hesaplama girdileri

Her hesaplama çalışması ileride aşağıdaki içeriği değişmez bir snapshot olarak
saklar:

- Gerçek canonical snapshot içeriği (`content_json`)
- `input_snapshot_hash`
- `rules_catalog_version`
- `methodology_version`
- `cn_catalog_version`
- `factor_catalog_version`
- Oluşturma zamanı ve tenant kimliği

`core.calculation.snapshot.InputSnapshot` bu sözleşmeyi şimdiden tanımlar.
Snapshot içeriği hash ile doğrulanır; snapshot nesnesi frozen'dır. Hesaplama
sürümünün kalıcı repository/store uygulaması hesaplama diliminde eklenecek ve
oluşturulmuş snapshot üzerine yazma yerine yeni bir snapshot/version kaydı
oluşturacaktır.

## Kanıt dosyası güvenliği

Kanıt metadata'sı ile gerçek dosya depolama mekanizması ayrı katmanlardır:

```text
EvidenceRepository (metadata, tenant-scoped)
EvidenceStorage (bytes/object/file storage)
EvidenceAccessPolicy (tenant + user authorization)
```

Her kanıt için dosya kimliği, SHA-256 bütünlük özeti, sürüm geçmişi, statü,
ilişkili faaliyet verileri, saklama politikası ve yedekleme doğrulama durumu
ayrı alanlardır. Yükleme, okuma ve indirme işlemleri hem tenant hem kullanıcı
yetkisi kontrolünden geçmelidir. Hash doğrulaması, sürüm geçmişi, yedekleme
kontrolü ve saklama politikası ayrı kontrollerdir.

Kanıt altyapısı ilk foundation diliminde yürütülmeyecek; ancak tenant izolasyon
testleri belge metadata'sı, erişim ve indirme kontrollerini kapsayacak şekilde
hesaplama/kanıt diliminde zorunlu olacaktır.

## Progressive profiling

Firma profili tek seferde bütün alanları zorunlu kılmaz. Minimum kimlik, rol ve
sektör bilgisiyle oluşturulur; AB ticari ilişkisi, tesis, ürün, faaliyet verisi
ve hesaplama hazırlığı aşamalı olarak tamamlanır. Profil servisi eksik alanları,
blokajları ve önerilen sonraki adımı döndürür.
