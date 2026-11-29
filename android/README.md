# KAOM Briç Akademi Android

Android uygulaması `https://altuncay.github.io/defanscalisalim/` adresini WebView içinde açar. İnternet bağlantısı gerekir; web sitesindeki değişiklikler uygulamaya ayrıca içerik eklenmeden görünür. İlerleme, uygulamanın WebView depolamasında tutulur ve telefonun tarayıcısındaki ilerlemeden ayrıdır.

## Derleme

JDK 17, Android SDK Platform 35 ve Gradle 8.9 ile:

```sh
cd android
gradle :app:assembleDebug
```

Çıktı `app/build/outputs/apk/debug/app-debug.apk` konumundadır. GitHub Actions üzerindeki **Android APK** iş akışı da aynı APK'yı 30 gün süreyle artefakt olarak saklar.

Bu, test amaçlı debug imzalı bir APK'dır. GitHub Actions her yeni ortamda farklı bir debug anahtarı oluşturabileceğinden sonraki APK mevcut uygulamanın üzerine kurulamayabilir. Kalıcı dağıtım ve Play Store için güvenli biçimde saklanan bir yayın imzalama anahtarıyla release derlemesi hazırlanmalıdır; anahtar veya şifre depoya eklenmemelidir.
