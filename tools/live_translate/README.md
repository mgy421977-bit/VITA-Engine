# VITA Live Translate

Windows 10/11 x64 için taşınabilir canlı toplantı çeviri prototipi.

## Ne yapar?

- Zoom'un bilgisayardan çıkan sesini Windows hoparlör loopback üzerinden yakalar.
- Ham sesi diske kaydetmez.
- Yaklaşık 2.4 saniyelik ses parçalarını konuşma-metne dönüştürür.
- Kaynak dili otomatik algılayabilir.
- Metni seçilen hedef dile çevirir.
- Sesli cevap üretmez; yalnızca ekranda altyazı gösterir.
- OpenAI API anahtarı uygulama içinde kalır ve varsayılan olarak diske yazılmaz.

## Kullanım

1. Windows'ta Zoom'u normal şekilde açın ve toplantıya katılın.
2. `VITA-LiveTranslate.exe` dosyasını çalıştırın.
3. OpenAI API Key girin.
4. Zoom sesinin çıktığı hoparlörü seçin.
5. Kaynak ve hedef dili seçin.
6. `Çeviriyi Başlat` düğmesine basın.

## Önemli

Bu sürüm Zoom istemcisinin içine gizlice bağlanmaz ve toplantı sesini yetkisiz biçimde ele geçirmez. Kullanıcının Windows ses çıkışından erişebildiği sesi işler. Toplantı katılımcılarının bilgilendirilmesi, kurum politikaları ve uygulanabilir kişisel veri kuralları kullanıcı tarafından gözetilmelidir.

Bu ilk sürüm ham ses kaydı yapmaz. Çeviri için ses parçaları internet üzerinden API sağlayıcısına gönderilir. Gerçek anlamda tamamen yerel/offline sürüm sonraki fazda ayrı bir STT + çeviri modeliyle yapılabilir.

## Portable EXE

GitHub Actions Windows runner üzerinde `VITA-LiveTranslate-Windows-x64.zip` üretir. ZIP içindeki tek EXE kurulumsuz çalışacak şekilde PyInstaller ile paketlenir.

Kaynak koddan çalıştırmak için:

```powershell
python -m pip install -r tools/live_translate/requirements.txt
python tools/live_translate/app.py
```

Build:

```powershell
powershell -ExecutionPolicy Bypass -File tools/live_translate/build.ps1
```
