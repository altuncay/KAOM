globalThis.DEFENSE_SIGNALS = {
  sourceDate: 'Kasım 2025',
  signals: [
    { name: 'Apel', meaning: 'En küçük kart: istemiyorum; büyük kart: istiyorum.' },
    { name: 'Sayı', meaning: 'En küçük kart: tek sayıda kart.' },
    { name: 'Preferans', meaning: 'Diğer renklerden birini tercih ettiğini gösterir.' },
  ],
  sequence: 'Önce hangi bilgi verildiyse, ardından mümkünse bir sonraki sinyal verilir. Örneğin önce sayı verildiyse, rengin ikinci turunda bunu mümkünse preferans izlemelidir.',
  sections: [
    {
      title: 'Renk kontratında As ve Rua ile atak',
      cards: [
        {
          title: 'As mı, Rua mı?',
          points: [
            'As ve Rua varken renk kontratına hemen her zaman As ile başlanır.',
            'Rua ile başlanan iki istisna: AK sek (doubleton) olması veya başka bir renkte singleton/şigan bulunması.',
          ],
        },
        {
          title: 'Ortak As çektiğinde',
          points: [
            'Yerde Qx, Qxx veya Qxxx varsa sayı verilir.',
            'Yerde tek kart varsa preferans verilir.',
            'İkinci turda ortanca kartın verilmesi, renk tercihi olmadığını ve renge devam istendiğini gösterebilir.',
            'Deklaranın tek/şigan olduğu biliniyor ve ortak da bunu biliyorsa yine preferans verilir. Yerde 5 kart olduğunda da preferans mantıklıdır.',
          ],
        },
        {
          title: 'Ortak Rua ile başladıysa',
          points: [
            'Rua sonrası As ile devam edip ortağın tercih ettiği renge dönmesi, AR sek olduğunu gösterir.',
            'Rua sonrası başka renge dönerse, döndüğü renk kısa olabilir veya başka renkte şiganı vardır. Döndüğü renkte As varsa alın ve işaret edilen renge dönün; diğer durumlarda olanaklıysa preferans verin.',
            'Yerde dam varsa hemen preferans verin: ortak AK/K sek olabilir, AK yanında kısalık taşıyabilir ya da Kx ile çakma umuduyla çıkmış olabilir.',
            'Yerde 3 boş kart (xxx) varsa apel verin (elde Vale veya As varsa cesaret veren kart). Ortak KQ’dan çıkmış olabilir; As ile devam ederse ikinci karta preferans verin.',
            'Yerde Axx varsa apel verin (elde Vale varsa cesaret veren kart); deklaran elindeki Vale ile bağışlamış olabilir.',
          ],
        },
        {
          title: 'Küçük kart/marka (6–7–8) ile atak',
          points: [
            'Koz kontratında yerde kazanan singleton varsa preferans; kazanan kart daha uzun bir renkteyse sayı daha mantıklı olabilir.',
            'Her eldeki diğer bilgiler de değerlendirilmelidir.',
          ],
        },
      ],
      rule: 'Karar vermek zor olduğunda kaynakta verilen pratik kural: “Yerde 3 kart varsa apel; yerde 2–4 kart varsa sayı (Qxx hariç).” Konuşmaları, atak kartını ve yeri birlikte değerlendirin.',
    },
    {
      title: 'NT kontratında onörle atak',
      cards: [
        {
          title: 'As atağı',
          points: [
            'Olası eller: AKxx, AKJx; nadiren AKx, AQx.',
            'Genellikle damı sorar; nadiren rua da sorabilir. Apel verin.',
          ],
        },
        {
          title: 'Rua atağı',
          points: [
            'Genellikle 5+ kartlı renkten yapılır. Olası diziler: KQ10xx, KQ9xx, KQJxx, AKJxx, AKJ10x.',
            'Kaç kart olursa olsun eldeki onörü debloke edin; onör yoksa sayı verin.',
          ],
        },
        {
          title: 'Dam atağı',
          points: [
            'Olası diziler: AQJx, AQ10x, KQ10x, QJ10xx, QJ10x, QJ9xx, QJ9x; bazen KQ9x. Nadiren QJx veya KQx.',
            'Alttaki ya da üstteki onör için apel verin; iki kartlıysa debloke edin.',
          ],
        },
        {
          title: 'Vale ve 10’lu atağı',
          points: [
            'Vale: AJ10x, KJ10x, J108x gibi diziler.',
            '10’lu: genellikle A109x, K109x, Q109x; 5+ kartlı renkte AJ10xx, KJ10xxx. Nadiren 109x gibi sekans başı.',
          ],
        },
        {
          title: 'Kırık iç sekanslar',
          points: [
            'KQJx veya AKQx: Dam ile çıkın; As, Vale veya 10’lu için apel isteyin. İki kartlıysa debloke edin; KQJx için renk değiştirin.',
            'AKJ10: Rua ile çıkın. Elde onör varsa debloke edin; yoksa sayı verin.',
          ],
        },
      ],
      rule: 'Özet: As ilgi sorar (ör. Q varsa büyük); K kesin debloke ister, kısadan çıkılmaz; Q ilgi sorar (ör. KQx).',
    },
    {
      title: 'NT kontratında küçük kartla atak',
      cards: [
        {
          title: 'Yerin kazandığı kart sayısı',
          points: [
            'Yerden tek veya iki kartlı onörle kazanılınca apel verin. Deklarasyonda belirsizlik yoksa preferans verin.',
            'Yerden üç veya daha fazla kartla kazanılınca preferans verin.',
          ],
        },
        {
          title: 'Rakibin ilk girdiği renk',
          points: [
            'Smith-Echo: Atak kartını alıp, rakibin ilk girdiği renge atak rengiyle ilgiyi göstermek için sinyal verin.',
            'Sayı: Yere antre sorunu varsa ve rakipte/ortakta As ya da K bulunuyorsa, ne zaman alacağını anlayabilmesi için sayı verin.',
            'Preferans: Smith-Echo veya sayı vermek anlamsız/gereksiz görünüyorsa tercih bildirin.',
          ],
        },
      ],
      rule: 'Her eldeki konuşmaları, atak kartını ve yeri birlikte değerlendirin.',
    },
  ],
  discardSignals: {
    title: 'DEFOSLARIMIZ (o/e1st)',
    intro: 'Tek/Çift Defos, ilk atılan sayı kartıyla hem o rengi isteyip istemediğinizi hem de hangi yan rengi tercih ettiğinizi gösteren basit bir savunma sinyalidir. Sonraki defos kartımız/kartlarımız ile o rengin sayı bilgisini veririz.',
    rules: [
      { title: 'Tek sayı kartı', cards: '9, 7, 5, 3', meaning: 'Atılan rengi ister.' },
      { title: 'Yüksek çift kart', cards: '8, 6, 4', meaning: 'Atılan rengi istemez, yüksek yan rengi gösterir.' },
      { title: 'Düşük çift kart', cards: '2 ve çoğu zaman 4', meaning: 'Atılan rengi istemez, düşük yan rengi gösterir.' },
    ],
  },
  questions: [
    {
      question: 'Koz kontratına AKx’den ne atak ediyorsunuz?',
      answer: 'Başka bir renkte şigan veya singleton varsa Rua; bunun dışında her zaman As.',
    },
    {
      question: 'Koz kontratına AK sekten (doubleton) ne atak ediyorsunuz?',
      answer: 'Her zaman K. As ile devam edildiğinde ortak preferans verir; böylece AR sek olduğu anlaşılır.',
    },
    {
      question: 'Koz kontratlarına çıktığınız ve sekans başı gösteren en küçük kart hangisidir?',
      answer: '1098 (987’den 8).',
    },
    {
      question: 'Koz ve sanzatu kontratlarına kırık iç sekanstan (KJ10, Q109, Q109xx) ne çıkıyorsunuz?',
      answer: 'Kozda iç sekansın büyüğü. NT’de 3–4 kart varsa iç sekansın büyüğü, 5+ kart varsa küçüğü.',
    },
    {
      question: 'Koz ve sanzatu kontratlarına iki boşluklu kırık iç sekanstan (K109, Q98) ne çıkıyorsunuz?',
      answer: 'Kozda iç sekansın büyüğü. NT’de 3–4 kart varsa iç sekansın büyüğü, 5+ kart varsa küçüğü.',
    },
    {
      question: 'Koz kontratlarına atak ederken, çıkış renginin ortağın rengi olması çıkacağınız kartı etkiler mi?',
      answer: 'Elimizdeki kart sayısı belli olduğunda preferansiyel atak yapılır. Örneğin ortağa fit verdikten sonra J73’ten J atağı diğer renklerin büyüğünü; 864’ten 4 atağı diğer renklerin küçüğünü tercih eder. 864’ten 6 normal ataktır, renk tercihi bildirmez.',
    },
    {
      question: 'Soru 14’ü ortağın rengini desteklemediğiniz durum için tekrar yanıtlayın.',
      answer: 'Preferansiyel atak söz konusu değildir. Özellikle sıçramalı konuşmalar olmuşsa, defansı yönlendirmek veya ikinci atağı kimin yapacağına karar vermek için Kxx’ten K atağı yapılabilir.',
    },
    {
      question: 'Sanzatu kontratına marka (küçük kart) ile atak ederken neye göre çıkıyorsunuz?',
      answer: '2–4: Onör varsa (en küçük onör 10’lu) 4. kartı, onör yoksa 2. kartı çıkarız.',
    },
    {
      question: 'Sanzatu kontratına marka ile atak ederken, çıkış renginin ortağın rengi olması atak kartını değiştirebilir mi?',
      answer: 'Hayır. 2–4.',
    },
    {
      question: 'Koz kontratında kozunuzun sayısını ortağa anlatabiliyor musunuz?',
      answer: 'Ortak bize çaka verdiğinde, birden fazla kez çakabilmek için önce büyük sonra küçük koz gösterirsek hâlâ kozumuz kaldığını bilir.',
    },
    {
      question: 'Koz kontratında kupunuz olduğunu ortağa anlatabiliyor musunuz?',
      answer: 'Yan renkte AK varsa K çekip başka renk oynayarak kalan renge çakacağınızı anlatırsınız. K’dan sonra A çekip başka renge giderseniz, o renkte AR sek olduğunu anlatırsınız.',
    },
    {
      question: 'Koz ve sanzatu kontratlarında oyun içi dönüşleri nasıl yapıyorsunuz?',
      answer: 'Kalan kart sayımıza göre, standardımıza uygun atakları yapıyoruz.',
    },
    {
      question: 'Koz kontratlarında koza uyarken bir anlaşmanız var mı?',
      answer: 'Atakla ilgili problem yoksa küçük-büyük vermek küçük renge preferans olabilir ya da hiçbir anlam taşımayabilir. Büyük-küçük vermek kesinlikle büyük renge preferanstır.',
    },
    {
      question: 'Sanzatu kontratlarında Smith-Echo uyguluyor musunuz?',
      answer: 'Evet, her zaman büyük kartla. Ancak deklaranın atağı alıp girdiği ilk rengin sayısını göstermek daha önemliyse Smith-Echo yerine sayı veriyoruz.',
    },
    {
      question: 'Koz ve sanzatu kontratlarında defosları nasıl oynuyorsunuz?',
      answer: 'İlk defosla bir renge ilgi veya ilgisizlik gösteririz; ikinci defosla atılan rengin sayısını bildiririz. İlk defosu yapmadan önce ilk iki defosu planlamak gerekir.',
    },
    {
      question: 'Deklaranın tek veya iki renkli (dağılımsal) bir eli varsa (4 majör açışı gibi), ataktan As çeken ortağa hangi bilgiyi verirsiniz?',
      answer: 'Atak yapılan renk yerde birden fazla ise (3 kart olsa bile) sayı veririz; deklaranın el dağılımını hızla çözmek gerekir. Yerde tek kart varsa preferans vermeye devam ederiz.',
    },
    {
      question: 'Kozlu oyunda atak yaptığımızda yerdeki kart sayısının önemi nedir?',
      answer: 'Karar vermek zor olduğunda: yerde 3 kart varsa apel, 2 veya 4 kart varsa sayı, 1 veya 5 kart varsa preferans veririz.',
    },
  ],
};
