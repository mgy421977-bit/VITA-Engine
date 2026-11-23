# VITA Live Translate

Windows 10/11 x64 için yerel çalışan canlı toplantı altyazı ve çeviri prototipi.

## Ne yapar?

- Windows ses çıkışını loopback üzerinden yakalar veya kullanıcının izin verdiği yerel Zoom transcript/altyazı dosyalarını izler.
- Ham toplantı sesini kalıcı olarak kaydetmez.
- Konuşmayı yerel Faster-Whisper modeliyle metne dönüştürür.
- Metni yerel Argos Translate modeliyle Türkçe/İngilizce arasında çevirir.
- İsteğe bağlı konuşmacı tanıma için yerel embedding ve kullanıcının verdiği adı saklar; ham ses örneğini saklamaz.
- OpenAI API anahtarı istemez ve ses/metni bir bulut API'sine göndermez.

## İlk çalıştırma ve internet gereksinimi

İlk çalıştırmada Whisper modeli ve seçilen dil çifti için Argos Translate paketi indirilir. Bu ilk model/paket indirmeleri için internet bağlantısı gerekir. İndirme tamamlandıktan sonra konuşma tanıma ve çeviri cihaz üzerinde çalışır. Model dosyaları yerel uygulama veri klasöründe tutulur.

## Kullanım

1. Windows'ta Zoom'u normal şekilde açın ve toplantıya katılın.
2. `VITA-LiveTranslate.exe` dosyasını çalıştırın.
3. Zoom sesinin çıktığı Windows ses kaynağını seçin.
4. Kaynak ve hedef dili seçin.
5. İsterseniz konuşmacı tanıma için adı girip ses profilini tanıtın.
6. Canlı çeviriyi başlatın.

Zoom transcript/metadata köprüsü, ilgili yerel Zoom kayıt klasörlerini izlemeye başlamadan önce açık kullanıcı onayı ister.

## Gizlilik ve sınırlar

- Uygulama Zoom istemcisine gizlice bağlanmaz ve izinleri aşmaz.
- Ham ses kaydı tutmaz; ses parçaları yerel STT işleminde bellek içinde kullanılır.
- Konuşmacı profillerinde yalnızca yerel embedding ve kullanıcının girdiği isim saklanır.
- Yerel Zoom transcript dosyaları, yalnızca kullanıcı onayından sonra okunur. Katılımcıların bilgilendirilmesi ve kurum/kişisel veri kuralları kullanıcı sorumluluğundadır.
- Bu uygulama VITA SKDM Core veya ANNE runtime entegrasyonu değildir; bağımsız bir masaüstü prototipidir.

## Portable EXE

GitHub Actions Windows runner üzerinde `VITA-LiveTranslate-Windows-x64.zip` üretir. ZIP içindeki tek EXE PyInstaller ile paketlenir.

Kaynak koddan çalıştırmak için:

```powershell
python -m pip install -r tools/live_translate/requirements.txt
python tools/live_translate/app.py
```

Build:

```powershell
powershell -ExecutionPolicy Bypass -File tools/live_translate/build.ps1
```
