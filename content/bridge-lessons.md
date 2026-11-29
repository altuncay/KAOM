# Köprü dersleri: kaynak ve kullanım

## Kapsam ve sınırlar

2024 DOCX'teki kırmızı başlıklı **26 bölüm** aktarılmıştır: 16 Defans, 10 Yer Oyunu. Yer Oyunu'ndaki dört `a)`–`d)` alt başlığı bağımsız derslerdir ve üst derslerine `parentId` ile bağlıdır. `c)` ve `d)` aynı başlığı taşır; kimlikleri farklıdır. Bölümlerdeki 75 görselin tamamı orijinal PNG/JPEG baytlarıyla ve metin arasındaki konumlarıyla aktarılmıştır. Kapaktaki ayrı logo kapsam dışıdır. Belgede Word tablosu yoktur; görsel içindeki dağılım ve deklarasyon tabloları görsel olarak korunur.

Metin kaynakta olduğu gibi bırakılmıştır; yazım, briç terminolojisi veya oyun analizleri doğrulanıp düzeltilmemiştir. Örneğin `declarer-257`, 276–278. paragraflarda planlama sorusuna yalnızca “Küçük kör ile çakarsak batacağız!” açıklamasını verir; bundan tam bir çözüm üretilmemiştir. Bazı örnekler dört eli baştan gösterir, bazı soruların yanıtı aynı paragraftadır ve bazı başlıklarda açık soru yoktur. Bu nedenle soru işareti otomatik olarak cevap sınırı değildir.

Dokuz konuda birer kaynak sorusu elle ayrılmıştır; bunlar da bir briç eğitmeni tarafından kontrol edilmelidir:

| Ders | Soru/şekil paragrafı | Kaynak açıklaması paragrafı |
|---|---|---|
| `defense-087` | 93, 95 | 96, 97 |
| `defense-123` | 125, 127 | 128, 129 |
| `defense-139` | 140, 142 | 143, 145, 146 |
| `defense-148` | 173, 175 | 176–178 |
| `defense-180` | 182–185 | 187–191 |
| `declarer-231` | 241, 242 | 243–245 |
| `declarer-257` | 281, 282, 284 | 285, 286 |
| `declarer-374` | 378, 380 | 381–384, 386, 387 |
| `declarer-398` | 403–405 | 406–409 |

Paragraf numaraları sıfırdan başlayan DOCX `body` çocuk indeksleridir; aradaki boş paragraflar tam kaynak görünümünde kalır. `defense-180` sorusu özgün deklarasyon şekli 182'yi içerir; Qxx atağını açıkça söyleyen 181 girişe alınmamıştır. `declarer-374` için çözüm yöntemini söyleyen 375 ve ipuçları 381–382 soru öncesinde gösterilmemelidir. `declarer-398` sorusunun açıklaması koşulludur; tek doğru kart diye otomatik puanlanmamalıdır.

Her bölüm için `introParagraphs` elle seçilmiştir: varsa soru öncesinde gösterilebilecek kaynak öğretim metni/şekilleri, yoksa boş dizi. Dokuz sorulu bölümden yalnız `defense-148`, `declarer-231` ve `declarer-257` için sorunun belirli yanıtını söylemeyen ayrı öğretici giriş seçilebilmiştir; diğer altı bölümde güvenli ayrı giriş yoktur. Diğer 17 bölümde bunlar çözümlü anlatım da içerebilir; soru olmadığından `exerciseStatus: "study_only"` olarak etiketlenirler, sınav olarak gösterilmezler. Bunlar:

- `defense-002`, `019`, `026`, `040`, `056`, `065`, `069`, `099`, `112`, `193`, `208`
- `declarer-303`, `332`, `334`, `347`, `354`, `365`

Her birinin `exerciseNote` alanı sebebi açıklar. `defense-056` ve `declarer-334` sorularının şekilleri dört eli açar; `defense-099` sorusu cevabı önceden anlatan bir varyasyona bağlıdır; `defense-208`'de anlatılan durum açık bir karar sorusu değildir. Diğerlerinde soru yoktur, soru ve çözüm aynı paragraftadır veya giriş çözümlü örnektir. `defense-148`, `declarer-231` ve `declarer-374`'teki diğer bazı soruların şekilleri de dört eli açar; `declarer-257`'deki ilk plan sorusunun şekli dört eli açar ve yazılı açıklaması tam değildir. Bunları otomatik olarak yeni sınava dönüştürmeyin.

`questionCandidates` yalnızca editörün soru işaretli paragrafları bulması içindir; bunları öğrenciye cevap öncesi göstermeyin. Sorulu derslerdeki `exerciseNote` da editör içindir; soru öncesi öğrenciye göstermeyin. Tüm derslerin ve seçilmiş örneklerin `reviewRequired` alanı `true`'dur.

PDF, Word 2016 tarafından üretilmiş, 37 sayfalık aynı başlıklı bir belgedir; PDF'nin yazı tipi kodlaması ve resim nesneleri incelenmiştir. Bu aktarım DOCX'i esas alır; PDF ile sayfa sayfa metin/görsel karşılaştırması yapılmamıştır. Özellikle resimlerdeki tam ellerin gizlenmesi, briç doğruluğu, açık olmayan cevaplar ve PDF ile farklar insan incelemesi gerektirir. Word'ün yazı tipi, renk, hizalama ve sayfa düzeni aktarılmaz; satır sonları, sekmeler, paragraflar ve görsel sırası korunur. DOCX'in başlık/kapak alanı ders içeriğine dahil değildir.

## Statik sitede kullanım

Kök dizindeki HTML'e `<script src="content/bridge-lessons.js"></script>` ekleyin. `globalThis.BRIDGE_LESSONS.groups` sırasıyla `{id, title, lessons}` içerir. Her ders `{id, title, parentId, sourceLabel, sourceParagraph, introParagraphs, exerciseStatus, exerciseNote, questionCandidates, exercise, source}` alanlarına sahiptir. `source`, `{sourceParagraph, items}` dizisidir. `items` sıralı `{type:"text", text}` veya `{type:"image", src, alt, widthEmu, heightEmu, sha256}` nesneleridir. Boş paragrafın `items` dizisi boş olabilir. Metni `textContent` ile, görselleri `img.src` ve `img.alt` ile gösterin; sekme/satır sonları için `white-space: pre-wrap` kullanın. Görselleri en-boy oranını koruyarak (`max-width:100%; height:auto`) gösterin. `src` yolları site kökündeki HTML'e göredir; alt dizindeki sayfalar için site taban URL'sine göre çözün.

Gezinmede `groups` ve her grubun `lessons` sırasını koruyun, `parentId` olan dersleri üst başlığın altında listeleyin; kimlik olarak başlığı değil `id` kullanın. Önce yalnız `introParagraphs` numaralarına karşılık gelen kaynak bloklarını gösterin. `exerciseStatus === "source_question"` ise `exercise.introParagraphs` aynı giriş dizisini taşır; ardından yalnız `exercise.questionParagraphs` bloklarını ve bir yazılı cevap alanını gösterin. Kullanıcının cevabından sonra “Kaynak açıklamasını göster” ile yalnız `exercise.answerParagraphs` bloklarını açın. Tam kaynak ayrı ve açıkça etiketli bir düğmeyle **cevap sonrasında** gösterilebilir. `study_only` durumunda `exerciseNote` ile ayrı soru bulunmadığını açıklayın, quiz/cevap alanı açmayın; tam kaynak okunabilir. Bir bölümün diğer örneklerini veya üst dersin tam kaynağını soru öncesinde otomatik göstermeyin. Kullanıcı cevabını kaynak açıklamasıyla kendisi karşılaştırır; anahtar veya doğru/yanlış puanlaması yoktur.

Veri dosyası cevapları da içerir: bu düzenleme ekranda yanlışlıkla görünmelerini önler, ağ/geliştirici araçları karşısında gizlilik sağlamaz. Bir sorudan önce tüm `source` dizisini, aday soruları veya başka örneklerin çözümlerini önizleme olarak göstermeyin.

## Yeniden üretme ve doğrulama

```sh
python scripts/extract_bridge_lessons.py /path/to/DEFANS_ve_YER_OYUNU_TEKN_KLER_2024.docx
node --test tests/bridge-lessons.test.cjs
```

Komut proje kökünden çalıştırılır; yalnızca Python standart kütüphanesini kullanır. Betik güvenli sınırlar için beklenen DOCX SHA-256 değerini (`1074b1a390aa8f2acd0688ef360c91adf57eae914d83ad6843d635671c3fa2f7`), başlık/görsel sayısını ve paragraf kapsamını kontrol eder; farklı belge veya desteklenmeyen şekil yapısında durur. Çıktı `content/bridge-lessons.js` ve `content/bridge-images/` içindedir. Kaynak PDF SHA-256: `31fb0ad22c7b9efdc15f4fea7763caf258e01006d51a0278579ba01234a19124`.
