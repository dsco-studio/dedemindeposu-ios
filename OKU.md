# dedemindeposu-ios
Dedemin Deposu iOS derleme deposu (GİZLİ). Çay Ocağı'ndaki `cayocagi-ios` düzeninin aynısı.

Unity'den çıkan Xcode projesi `xcode/NN_ad.tgz.part-NN` (90 MB'lık parçalar, 4 paket: 01_source, 02_il2cpp,
03_frameworks, 04_rest) olarak buraya konur; `main`'e gönderilince GitHub Actions (bulut Mac, `macos-15`)
birleştirir, derler, imzalar ve TestFlight'a yükler. Build numarası = çalıştırma sayısı + 1.

## Bir kez yapılacaklar
- GitHub'da gizli depo `dsco-studio/dedemindeposu-ios`.
- Settings → Secrets and variables → Actions: `ASC_KEY_ID`, `ASC_ISSUER_ID`, `ASC_KEY_P8` (.p8 dosyasının tüm içeriği).
  Anahtar App Store Connect → Users and Access → Integrations; rolü **Admin** olmalı (bulut imzası için).
- Apple Developer → Devices'ta en az 1 cihaz kayıtlı olmalı (yoksa arşivleme "no devices" hatası verir).

## Yeni derleme
1. Unity: `Dedemin Deposu/Build/istek.txt` = `ios` (ya da menü "Dedemin Deposu/iOS Xcode projesi üret") → `C:\Dedemin Deposu\Build\iOS`
2. `xcode/` içindeki eski parçaları sil → Claude `bash paketle.sh` çalıştırır
3. `git add -A && git commit -m "build N" && git push` → Actions → TestFlight (5–30 dk işlenir)
4. Disk az: iş bitince `C:\Dedemin Deposu\Build\iOS` silinebilir.
