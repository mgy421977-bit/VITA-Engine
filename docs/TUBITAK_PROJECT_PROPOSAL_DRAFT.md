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


## 13. Applicant-specific project plan update (12 October 2026)

### Confirmed planning inputs
- Current project team: founder only.
- Software implementation: intended to be procured externally; supplier and scope are not yet selected/contracted.
- Pilot customer: being sought; no pilot commitment is claimed.
- Previous TÜBİTAK application: applicant reports no previous application.
- Founder availability: full-time planned for the project.
- These are applicant-provided planning facts and should be re-confirmed before submission where relevant.

### Proposed work packages, ownership and duration
The 12-month plan is provisional and must be checked against the selected call, eligible costs, procurement rules and actual project start date.

| WP | Months | Accountable lead | Contributors | Deliverable and acceptance evidence |
|---|---|---|---|---|
| WP1 — Requirements and baseline | 1–2 | Founder / project lead | External energy reviewer; prospective users | Requirements and data dictionary approved; baseline protocol; anonymized reference cases; recorded interview findings |
| WP2 — Engineering calculation core | 2–4 | Founder / product owner | Contracted software developer; energy reviewer | Versioned calculation modules; unit/boundary tests; explicit assumptions and fail-closed behaviour for critical missing inputs |
| WP3 — Catalog-to-BOM-to-quote workflow | 3–6 | Founder / product owner | Contracted developer; procurement/finance input | Product-price linkage, indicative BOM and quote prototype; reconciliation against reviewed test cases |
| WP4 — Provenance, consistency and review gate | 4–7 | Founder / validation owner | Contracted developer; independent reviewer | Input/source/version/warning trace; injected-error tests; human-review status; reproducibility evidence |
| WP5 — BESS scenario engine | 6–9 | Founder / technical lead | Contracted developer; qualified electrical/energy expert | Defined load-profile cases; power/energy constraints; assumptions and limits; benchmark report against expert-reviewed cases |
| WP6 — Pilot, evaluation and commercialization | 9–12 | Founder / project lead | Pilot customer if secured; developer; reviewer | Pilot or documented simulated evaluation if no pilot is secured; measured preparation-time comparison; feedback; commercialization plan |

The founder is accountable for requirements, product decisions, coordination, evidence integrity, customer discovery, acceptance of deliverables and commercialization. The external developer is responsible only for contracted technical deliverables. Engineering calculations that require professional judgment must be reviewed by a suitably qualified expert. No external person or customer is represented as committed until confirmed in writing.

### Budget approach — no unsupported amounts
Do not set a total project budget until the technical scope, procurement offers, personnel plan and call rules have been checked. Build the budget bottom-up from:
1. External software-development work packages, each with deliverables, milestones, acceptance tests, price offer and IP/source-code ownership terms.
2. Founder and any future eligible project personnel time, only in cost categories permitted by the call and supported by the applicable payroll/accounting evidence.
3. Independent engineering review, test design or validation services where eligible and justified.
4. Test infrastructure, software licences and equipment only where necessary, eligible and supported by quotations/usage rationale.
5. Pilot costs only if the pilot scope and customer participation are documented.

For every item record: WP, technical need, quantity/unit, supplier/price evidence, timing, eligibility check, acceptance evidence and owner. Ask the accountant/TÜBİTAK adviser to verify eligible cost classification and procurement conditions before committing expenditure. Do not assume that every external development or consultancy cost will be eligible or reimbursable. Do not sign a contract or incur costs on the assumption of funding before checking the call rules.

### Applicant-specific risks and mitigations
- **Single-founder capacity risk:** break work into milestone-based deliverables; use written specifications and acceptance tests; avoid a scope larger than the founder can supervise.
- **Supplier dependency/IP risk:** use a written development agreement defining deliverables, source-code repository access, documentation, security, confidentiality, defect fixes, IP rights and handover; confirm terms with legal/accounting support.
- **No pilot customer yet:** run structured discovery interviews early; seek a non-binding pilot letter only if the prospective customer genuinely agrees; define a fallback anonymized test protocol without describing it as a live customer pilot.
- **No prior TÜBİTAK application reported:** confirm applicant/company history and all eligibility declarations from official records; do not infer eligibility solely from this answer.
- **Founder full-time commitment:** document project time allocation and responsibility; confirm it is consistent with company operations and the program's rules.
- **Short application window:** separate mandatory application fields from supporting evidence; maintain a daily missing-items register and confirm current call dates/PRODİS status directly.

### Updated pre-submission evidence checklist
- [ ] Verify company legal form, SME status, establishment/registry information and authorized signatory.
- [ ] Confirm organization pre-registration status in PRODİS and current call-specific requirements.
- [ ] Confirm applicant's statement of no previous application against company records and any relevant program declarations.
- [ ] Prepare founder CV, project role and realistic time allocation.
- [ ] Obtain a scoped developer proposal with milestones, price, timeline, IP and repository handover terms.
- [ ] Identify a qualified independent engineering reviewer and request a written scope/offer if needed.
- [ ] Prepare an anonymized baseline project or explicitly labelled synthetic test set.
- [ ] Conduct and record prospective-customer interviews; do not claim a pilot until confirmed.
- [ ] Complete competitor/prior-art scan and substantiate the novelty hypothesis.
- [ ] Complete work-package budget with eligibility checks and price evidence.
- [ ] Attach reproducible test/CI evidence and label the tested commit.
- [ ] Verify all current call dates and submission rules before final submission.

**Status:** This update adapts the plan to the applicant's stated resources. It is still a planning draft, not a final PRODİS application, a budget approval, a supplier commitment, a pilot agreement or a TÜBİTAK eligibility determination.


## 14. External software development — request-for-quotation scope (draft)

### Purpose
Obtain comparable proposals for bounded implementation work that supports the research plan. This scope is not a purchase order, supplier selection, or statement that any cost is eligible for TÜBİTAK support. Confirm call-specific procurement and eligible-cost rules before contracting.

### Requested supplier deliverables
1. **Discovery and technical design:** review the repository and proposed MVP, document architecture, interfaces, dependencies, data model and delivery plan.
2. **Calculation-core hardening:** input schemas, units and validation, explicit assumptions, deterministic errors, output status labels, regression tests and documentation.
3. **Catalog-to-BOM-to-quote demonstrator:** technical product and commercial price linkage, indicative BOM, cost line items, quote calculation with transparent inputs and no fabricated prices.
4. **Traceability and review controls:** record input summary, catalog/product identifiers, source/effective dates where available, calculation/software version, assumptions, warnings and human-review state.
5. **BESS screening prototype:** load-profile input, power/energy limits, explicit assumptions and a small set of reviewed scenarios; no claim of bankable dispatch optimization unless separately scoped and validated.
6. **Integration seam for ANNE:** documented API/schema or adapter contract, with automated contract tests. Live integration is accepted only if actually implemented and demonstrated in the agreed environment.
7. **Testing and handover:** reproducible automated tests, CI run evidence, developer documentation, setup/deployment instructions, known-limitations register, source code committed to the owner-controlled repository, and handover session.

### Required proposal format
Ask each supplier to quote each work package separately and provide:
- fixed price or capped effort, currency, VAT treatment and payment milestones;
- named roles/seniority and estimated effort per role;
- schedule and dependencies;
- acceptance criteria and defect-fix period;
- assumptions, exclusions and third-party licence/API costs;
- repository access and code-review approach;
- security, confidentiality and customer-data handling;
- source-code, documentation and intellectual-property assignment/licence terms;
- subcontracting details and support/maintenance options;
- references or examples relevant to energy calculations, engineering software, data provenance or test automation.

### Acceptance and payment principles
Tie milestone payments to demonstrable deliverables and agreed acceptance tests, not merely elapsed time. The founder/project lead reviews product scope and evidence; a qualified energy specialist reviews engineering calculations and benchmark results. Record defects and remediation. Do not accept a “commercial-ready” label for preliminary estimates without the required input data and human review.

### Explicit exclusions unless separately approved
- Production-grade cloud hosting, SLA or 24/7 operations.
- Bankable PV yield, financial, grid, structural or construction design certification.
- Live market pricing feeds or paid third-party APIs.
- Full autonomous decision-making or automatic construction approval.
- Claims of live ANNE integration without an end-to-end demonstrated test.
- Any unpriced feature expansion outside the agreed work packages.

### Procurement and IP caution
Before contracting, obtain accountant/adviser confirmation of the relevant call rules, eligible costs, timing restrictions and procurement evidence requirements. The contract should clearly define ownership/licensing of new code, existing background IP, open-source dependencies, data rights, confidentiality, security, delivery of source code and documentation, and the right to maintain the software with another supplier. Legal review is recommended.

### Budget template (fill only from real offers)
| Cost line | WP | Quantity / effort | Supplier evidence | Amount (excl./incl. VAT as applicable) | Eligibility verified? |
|---|---|---|---|---|---|
| Discovery / architecture | WP1 | To be quoted | Written offer required | TBD | No |
| Calculation core and tests | WP2 | To be quoted | Written offer required | TBD | No |
| Catalog/BOM/quote workflow | WP3 | To be quoted | Written offer required | TBD | No |
| Traceability/review gate | WP4 | To be quoted | Written offer required | TBD | No |
| BESS screening prototype | WP5 | To be quoted | Written offer required | TBD | No |
| Integration, pilot support and handover | WP6 | To be quoted | Written offer required | TBD | No |
| Independent engineering validation | WP1/WP2/WP5/WP6 | Scope to be confirmed | Written offer required if external | TBD | No |

No total budget is proposed until written offers and eligibility checks exist.


## 14. Carbon, TR ETS and Green Taxonomy core — implementation update

A runnable deterministic screening core has been added in `compliance/sustainability_core.py` on the feature branch. This is an implementation milestone, not a completed commercial product or a formal compliance service.

### Implemented in code
- Carbon assessment for configured emission factors with exact-year lookup, Scope 2 electricity handling, source/factor status, warnings, calculation ID and timestamp.
- Adapter to the existing Turkish ETS preliminary rules engine; missing emissions capacity remains UNKNOWN and the result retains source, rule version and warnings.
- Separate generic checklist engines for EU Taxonomy and Turkish Green Taxonomy. Each requires an explicit framework version and activity code, records criteria states and evidence IDs, and returns missing-evidence information.
- Tests for carbon calculations, missing-factor fail-closed behaviour, estimated-data warnings, taxonomy unknown/negative/complete states, and ETS missing-capacity handling.
- A documented future adapter contract for ANNE AI / VITA Intelligence. No live runtime integration is claimed.

### Technical and regulatory boundary
The taxonomy checklist is a generic screening engine. It does not yet contain a complete authoritative catalogue of activities and technical screening criteria for either framework. A fully answered checklist is still labelled `POTENTIALLY_ALIGNED_REQUIRES_EXPERT_VERIFICATION`; it must not be represented as official alignment, certification, or assurance. EU and Turkish taxonomy rule sets must remain separate and versioned. Official texts, applicable activity classification, technical criteria, DNSH, minimum safeguards, evidence and effective dates must be validated by a qualified reviewer before rules are treated as authoritative.

The existing TR ETS check is also preliminary. Facility/activity scope, annexes, capacity definitions, thresholds and transitional provisions require current official-source and expert review. Missing inputs must remain UNKNOWN rather than being treated as compliant or out of scope.

### Revised work-package scope
- **WP1:** validate official source inventory, framework versions, target activities, customer needs and benchmark cases.
- **WP2:** harden carbon calculation inputs, factor provenance and deterministic result contracts.
- **WP3:** connect project/product/energy outputs to indicative BOM and quotation workflow.
- **WP4:** expand ETS readiness and implement reviewed, versioned taxonomy criteria, evidence handling, unknown states and review gates.
- **WP5:** BESS scenarios and carefully bounded emissions-impact estimates.
- **WP6:** expert-reviewed validation, user/pilot evaluation and commercialization evidence.

This scope is subject to call rules, realistic supplier quotes and expert availability. Do not claim regulatory completeness, pilot validation, or live ANNE integration until each is demonstrated with evidence.
