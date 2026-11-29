# Temel Seviye Deklare — kaynak ve veri sözleşmesi

Sunumun 15 slaydı, sunum sırasıyla birer ders olarak aktarılmıştır. Bu bir arayüz değişikliği değildir. `content/basic-bidding.js` tarayıcıda yüklenince `globalThis.BIDDING_LESSONS.groups[0]`, `id: "beginner-bidding"` ve `title: "Temel Seviye Deklare"` taşır. Entegrasyonda mevcut ders okuyucusuna bu grup sağlanmalıdır; dosya kendiliğinden sayfaya yüklenmez.

| Slayt | Başlık | PDF sayfası |
|---:|---|---:|
| 1 | KONUŞMA(BIDDING) SİSTEMİMİZE İLK BAKIŞ | — |
| 2 | OYUNUN AÇILMASI | 6 |
| 3 | Minimum El ile Oyun Açış prensiplerimiz | — |
| 4 | ORTAĞIMIZ 1 MİNÖR (♣ veya ♦) OYUN AÇTI, NASIL CEVAP VERECEĞİZ | 7 |
| 5 | ORTAĞIMIZ 1♥ OYUN AÇTI, NASIL CEVAP VERECEĞİZ | 8 |
| 6 | ORTAĞIMIZ 1♠ AÇTI NASIL CEVAP VERECEĞİZ | 9 |
| 7 | ORTAĞIMIZ 1 MAJÖR AÇTI, 13+ PUANIMIZ VARKEN (1 ÜZERİ 2 ZF) ? | 11 |
| 8 | ORTAĞIMIZ 1NT (SANZATU) OYUN AÇTI NASIL CEVAP VERECEĞİZ ? | 10 |
| 9 | 1 MİNÖR AÇTIK, ORTAK 1 MAJÖRÜNE NASIL DEVAM EDECEĞİZ ? | 12 |
| 10 | 1 seviyesinde renk açışımıza 1 seviyesinde yeni bir renk ile cevap veren ortağa öncelik sırasına göre; | — |
| 11 | Sıçramalı (ZAYIF) Oyun Açış prensiplerimiz | — |
| 12 | Zayıf Açış (2-3-4 seviyesi) ile Normal Açış (1 seviyesi) arası ellerde prensiplerimiz | — |
| 13 | Ortağımız Sıçramalı (ZAYIF) Oyun Açınca Nasıl Cevap veririz | — |
| 14 | Key Kart Sorusu ve Cevapları | — |
| 15 | Cevapçının GF konuşmaları | — |

Slayt 2 ve 4–9 yalnızca resim içeren şemalardır; başlıklar görsel olarak okunmuştur. 7. slaydın kesilmiş son soru işareti PDF sayfa 11'den tamamlanmıştır. Kaynak verisinde hem sunumdaki özgün PNG hem ilgili PDF sayfasının 180 dpi görüntüsü korunur; okuyucuda yalnızca daha net PDF görüntüsü ve büyütme bağlantısı gösterilir. 4. slaytta sağdaki kesilmiş yazı ve 7. slaytta kesilmiş başlık PDF'de tamamdır. PDF sırası 7/8. slaytlarda ters olsa da ders sırası sunumu izler. PDF'nin diğer sayfaları sunumun ilgili slaytları değildir ve derslere eklenmemiştir.

Kaynaklar farklı dönemlerdendir (PDF 2019, sunum 2026). Slayt 2'deki akış şeması 13–22 puan dışına pas dalı gösterirken, slayt 3 bazı 11–12 puanlık açışları anlatır; bu kaynak içi fark birleştirilip düzeltilmemiştir. 8. slayt 6+ majör kart için yanıtı okuyucuya bırakır; yanıt üretilmemiştir. Akış şemaları, içerdiği sorular ve cevaplarıyla birlikte sürekli anlatım olarak korunmuştur; hiçbirine yapay alıştırma oluşturulmamıştır. Briç içeriği bağımsız olarak doğrulanmamıştır. Metin slayt XML'inden, şekiller görsellerden aktarılmıştır; görsel metnin erişilebilir metin dökümü yoktur. Wingdings U+F0E0 ok karakteri `→` olarak dönüştürülmüştür. 15. slayttaki dört örnek metin kutusu konumlarına göre sıralanır; biçimlendirme ve iki sütunlu yerleşim korunmaz.

## Okuyucu sözleşmesi

Her dersin `id`, `title`, `parentId`, `sourceLabel`, `reflectionPrompt`, `introParagraphs`, `exerciseStatus`, `exerciseNote`, `source`, `exercise` alanları mevcut okuyucuyla uyumludur. `sourceSlide` 1'den başlayan sunum sırası, `sourceSlideXml` PPTX içindeki kaynak, `pdfPage` eşleşen 1'den başlayan PDF sayfası veya `null` değeridir. `source` sıralı `{sourceParagraph, items}` bloklarıdır; numaralar **ders içinde** 1'den başlayan blok kimlikleridir, fiziksel paragraf numarası değildir. `items` metin `{type:"text",text}` veya görsel `{type:"image",src,alt,widthEmu,heightEmu}` içerir; görsellere `sourceMedia` ya da `pdfPage` kaynak bilgisi eklenmiştir. Görsel yolları site köküne göredir. `introParagraphs` tüm blok kimliklerini içerir; tüm dersler `study_only` ve `exercise: null` değerindedir. Kaynak akışını ve resimlerin en-boy oranını koruyun, metni güvenli biçimde gösterin.

Temel kurs okuyucusu metindeki deklarelerde C/D/H/S harflerini renkli ♣/♦/♥/♠ sembolleri, tek başına N sanzatu kısaltmasını NT olarak gösterir; kaynak metin değiştirilmez. PDF şemaları kendi orijinal içeriğiyle görüntülenir.

## Yeniden üretme ve test

Python 3 standart kütüphanesi ve Poppler `pdftoppm` gerekir. Her iki girdinin SHA-256 değeri betikte sabitlenmiştir; farklı dosyalar reddedilir. PDF PNG çıktısı Poppler sürümüne göre bayt olarak değişebilir.

```sh
python scripts/extract_basic_bidding.py /path/to/BIDDING_basic.pptx /path/to/bridge_for_beginners_T_ALTUN.pdf
node --test tests/basic-bidding.test.cjs
```

Üretilen 14 görsel `content/basic-bidding-images/`, veri `content/basic-bidding.js` altındadır. Materyal kullanıcı tarafından sağlanmıştır; özel depoda tutulmalıdır.
