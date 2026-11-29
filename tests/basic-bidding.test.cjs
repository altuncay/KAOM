const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const vm = require('node:vm');

const root = path.join(__dirname, '..');
const context = {};
vm.runInNewContext(fs.readFileSync(path.join(root, 'content/basic-bidding.js'), 'utf8'), context);
const data = context.BIDDING_LESSONS;
const lessons = data.groups[0].lessons;
const titles = [
  'KONUŞMA(BIDDING) SİSTEMİMİZE İLK BAKIŞ',
  'OYUNUN AÇILMASI',
  'Minimum El ile Oyun Açış prensiplerimiz',
  'ORTAĞIMIZ 1 MİNÖR (♣ veya ♦) OYUN AÇTI, NASIL CEVAP VERECEĞİZ',
  'ORTAĞIMIZ 1♥ OYUN AÇTI, NASIL CEVAP VERECEĞİZ',
  'ORTAĞIMIZ 1♠ AÇTI NASIL CEVAP VERECEĞİZ',
  'ORTAĞIMIZ 1 MAJÖR AÇTI, 13+ PUANIMIZ VARKEN (1 ÜZERİ 2 ZF) ?',
  'ORTAĞIMIZ 1NT (SANZATU) OYUN AÇTI NASIL CEVAP VERECEĞİZ ?',
  '1 MİNÖR AÇTIK, ORTAK 1 MAJÖRÜNE NASIL DEVAM EDECEĞİZ ?',
  '1 seviyesinde renk açışımıza 1 seviyesinde yeni bir renk ile cevap veren ortağa öncelik sırasına göre;',
  'Sıçramalı (ZAYIF) Oyun Açış prensiplerimiz',
  'Zayıf Açış (2-3-4 seviyesi) ile Normal Açış (1 seviyesi) arası ellerde prensiplerimiz',
  'Ortağımız Sıçramalı (ZAYIF) Oyun Açınca Nasıl Cevap veririz',
  'Key Kart Sorusu ve Cevapları',
  'Cevapçının GF konuşmaları',
];
const pdfPages = {2: 6, 4: 7, 5: 8, 6: 9, 7: 11, 8: 10, 9: 12};
const originalHashes = {
  2: '10a97d875e71990af211a7c523b718181bd2a4f7d5d78780ff7b8bd88f488d4f',
  4: 'd1f59b107974315482d6f983b5cc30cc8dada61d30941e1fae34ef75cf6b8174',
  5: '76560446ce72084414825935ec69754018ac6f4c5e731dc5fe0d91b8b56fd828',
  6: 'c3f972b5b40d820bbca0210e3042044fac1f2ee289adc818917c5cff45167ed7',
  7: 'f20f07e7f0bc324294749ebbc30a4c0844f981529e2527e2b3d4f80715200499',
  8: '30f09d42bc0536836d495a1efb2bb0d7d2f28fed3be8fe6cc028f85db9b04bf5',
  9: '55130cb987485e6895b3650fc26942a66f637d7354788dbd0f36e2d3a5c29bcd',
};

test('browser global contains every slide heading in presentation order', () => {
  assert.equal(data.groups.length, 1);
  assert.equal(data.groups[0].id, 'beginner-bidding');
  assert.equal(data.groups[0].title, 'Temel Seviye Deklare');
  assert.deepEqual(Array.from(lessons, l => l.title), titles);
  assert.equal(new Set(lessons.map(l => l.id)).size, 15);
  lessons.forEach((lesson, i) => {
    assert.equal(lesson.sourceSlide, i + 1);
    assert.equal(lesson.sourceSlideXml, `ppt/slides/slide${i + 1}.xml`);
    assert.equal(lesson.pdfPage, pdfPages[i + 1] ?? null);
    assert.equal(lesson.parentId, null);
    assert.equal(lesson.sourceLabel, null);
    assert.equal(lesson.exerciseStatus, 'study_only');
    assert.equal(lesson.exercise, null);
    assert.ok(lesson.reflectionPrompt && lesson.exerciseNote);
    assert.ok(lesson.source.length);
    assert.deepEqual(Array.from(lesson.introParagraphs),
      Array.from(lesson.source, b => b.sourceParagraph));
    lesson.source.forEach((block, j) => {
      assert.equal(block.sourceParagraph, j + 1);
      assert.ok(block.items.length);
      for (const item of block.items) {
        assert.ok(item.type === 'text' ? item.text : item.type === 'image');
      }
    });
  });
});

test('all diagrams exist; presentation originals and matching PDF pages are retained', () => {
  let count = 0;
  for (const lesson of lessons) {
    const images = lesson.source.flatMap(b => Array.from(b.items)).filter(i => i.type === 'image');
    assert.equal(images.length, lesson.pdfPage ? 2 : 0);
    for (const image of images) {
      count++;
      assert.match(image.src, /^content\/basic-bidding-images\/slide-\d\d(?:-pdf-page-\d+)?\.png$/);
      assert.ok(image.alt && image.widthEmu > 0 && image.heightEmu > 0);
      const bytes = fs.readFileSync(path.join(root, image.src));
      assert.equal(bytes.subarray(0, 8).toString('hex'), '89504e470d0a1a0a');
      assert.ok(bytes.readUInt32BE(16) >= 980 && bytes.readUInt32BE(20) >= 650);
      if (image.pdfPage) {
        assert.equal(image.pdfPage, lesson.pdfPage);
        assert.ok(bytes.readUInt32BE(16) > 2000, 'PDF diagram remains high resolution');
      } else {
        assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),
          originalHashes[lesson.sourceSlide]);
      }
    }
  }
  assert.equal(count, 14);
});

test('key continuous slide text and all four New Minor examples survive extraction', () => {
  const text = n => lessons[n - 1].source.flatMap(b => Array.from(b.items))
    .filter(i => i.type === 'text').map(i => i.text).join('\n');
  assert.match(text(3), /Kaliteli 5’li minörü olan 11P/);
  assert.match(text(10), /FİT \(destek\)[\s\S]*DENGE \(NT\)[\s\S]*RENK[\s\S]*& GÜÇ/);
  assert.match(text(11), /Zayıf açılan rengin yanında 4lü majör olmaz\nZayıf açan oyuncuda 2 tane As olmaz/);
  assert.match(text(14), /5C: 1 ya da 4[\s\S]*5D: 0 ya da 3[\s\S]*5H: 2[\s\S]*5S: 2/);
  for (const example of ['2N - 3♣', '1N - 2♦', '1N - 2♣', '2N - 3♦']) {
    assert.ok(text(15).includes(example), example);
  }
});
