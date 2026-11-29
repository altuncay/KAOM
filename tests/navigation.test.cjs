const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
require('../content/bridge-lessons.js');
require('../content/basic-bidding.js');
require('../content/kaom-style-21.js');
require('../content/defense-signals.js');

const html = fs.readFileSync('index.html', 'utf8');
const script = html.slice(html.lastIndexOf('<script>') + 8, html.lastIndexOf('</script>'));

function application(initialState = {}) {
  const app = { innerHTML: '' };
  const storage = { value: JSON.stringify(initialState), getItem() { return this.value; }, setItem(k, v) { this.value = v; } };
  const events = {};
  const entries = [null];
  let position = 0;
  const history = {
    get state() { return entries[position]; },
    replaceState(state) { entries[position] = state; },
    pushState(state) { entries.splice(position + 1); entries.push(state); position++; },
    back() { if (position) { position--; events.popstate({ state: entries[position] }); } },
    forward() { if (position + 1 < entries.length) { position++; events.popstate({ state: entries[position] }); } },
  };
  const context = vm.createContext({
    document: { getElementById: () => app }, localStorage: storage, navigator: {},
    BRIDGE_LESSONS: globalThis.BRIDGE_LESSONS, BIDDING_LESSONS: globalThis.BIDDING_LESSONS,
    KAOM_STYLE_21: globalThis.KAOM_STYLE_21, DEFENSE_SIGNALS: globalThis.DEFENSE_SIGNALS, history,
    scrollTo() {}, addEventListener(name, fn) { events[name] = fn; }, setTimeout() {},
  });
  vm.runInContext(script, context);
  return { context, app, storage, history };
}

test('home presents the academy areas and keeps tests accessible', () => {
  const { context, app } = application({ '1-a': 1 });
  assert.match(app.innerHTML, /KAOM BRİÇ AKADEMİ/);
  assert.ok(app.innerHTML.indexOf('Temel Seviye Deklare') < app.innerHTML.indexOf('Defans Testleri'));
  assert.ok(app.innerHTML.indexOf('KAOM Style 2/1') < app.innerHTML.indexOf('Defans Testleri'));
  assert.ok(app.innerHTML.indexOf('KAOM Style 2/1') < app.innerHTML.indexOf('Haberleşme Sinyallerimiz'));
  assert.ok(app.innerHTML.indexOf('Haberleşme Sinyallerimiz') < app.innerHTML.indexOf('Defans Testleri'));
  assert.ok(app.innerHTML.indexOf('Haberleşme Sinyallerimiz') < app.innerHTML.indexOf('KAOM CC - 2026'));
  assert.ok(app.innerHTML.indexOf('KAOM CC - 2026') < app.innerHTML.indexOf('Defans Testleri'));
  assert.match(app.innerHTML, /href="content\/kaom-cc-2026\.pdf" target="_blank" rel="noopener"/);
  assert.ok(fs.existsSync('content/kaom-cc-2026.pdf'));
  assert.ok(app.innerHTML.indexOf('Temel Seviye Deklare') < app.innerHTML.indexOf('KAOM Style 2/1'));
  assert.match(app.innerHTML, /Defans Testleri/);
  assert.match(app.innerHTML, /Defans · İleri Düzey/);
  assert.match(app.innerHTML, /Yer Oyunu · İleri Düzey/);
  vm.runInContext('testsHome()', context);
  assert.match(app.innerHTML, /129 soru/);
  assert.match(app.innerHTML, /1 bildim/);
  vm.runInContext("openT('1')", context);
  assert.match(app.innerHTML, /onclick="backToMenu\(\)"/);
});

test('browser back and forward navigate between menus without duplicate entries', () => {
  const { context, app, history } = application();
  vm.runInContext("testsHome();openT('1');go(1)", context);
  history.back();
  assert.match(app.innerHTML, /Defans Testleri/);
  history.back();
  assert.match(app.innerHTML, /KAOM BRİÇ AKADEMİ/);
  history.forward();
  assert.match(app.innerHTML, /Defans Testleri/);
  vm.runInContext('backToMenu()', context);
  assert.match(app.innerHTML, /KAOM BRİÇ AKADEMİ/);
  vm.runInContext("lessonTopics('declarer');lessonShow('declarer','declarer-231')", context);
  history.back();
  assert.match(app.innerHTML, /Konu seçerek çalışmaya başla/);
  history.forward();
  assert.match(app.innerHTML, /Solumuz Sağımızın rengini atak ettiğinde/);
  vm.runInContext('backToMenu()', context);
  history.back();
  assert.match(app.innerHTML, /KAOM BRİÇ AKADEMİ/);
});

test('defense signals show notes before 17 individually hidden answers', () => {
  const { context, app, history } = application();
  vm.runInContext('signalConventions()', context);
  const questionsIndex = app.innerHTML.indexOf('SORU-CEVAP');
  const discardIndex = app.innerHTML.indexOf('DEFOSLARIMIZ (o/e1st)');
  assert.ok(discardIndex > app.innerHTML.indexOf('NT kontratında küçük kartla atak'));
  assert.ok(questionsIndex > discardIndex);
  assert.match(app.innerHTML, /ilk atılan sayı kartıyla hem o rengi isteyip istemediğinizi/);
  assert.match(app.innerHTML, /Sonraki defos kartımız\/kartlarımız ile o rengin sayı bilgisini veririz\./);
  assert.match(app.innerHTML, /Düşük çift kart[\s\S]*?Atılan rengi istemez, düşük yan rengi gösterir\./);
  assert.equal((app.innerHTML.match(/class="card signal-question"/g) || []).length, 17);
  assert.equal((app.innerHTML.match(/class="signal-answer-toggle"/g) || []).length, 17);
  assert.equal((app.innerHTML.match(/class="signal-answer" id="signal-answer-\d+" hidden>/g) || []).length, 17);
  assert.match(html, /\.signal-answer\{[^}]*color:#14532d/);
  assert.match(app.innerHTML, /Haberleşme Sinyallerimiz/);
  assert.match(app.innerHTML, /Qxx hariç/);
  const signalButton = {
    nextElementSibling: { hidden: true },
    expanded: 'false',
    getAttribute() { return this.expanded; },
    setAttribute(_name, value) { this.expanded = value; },
    textContent: '👀 Cevabı göster',
  };
  context.signalButton = signalButton;
  vm.runInContext('signalReveal(signalButton)', context);
  assert.equal(signalButton.nextElementSibling.hidden, false);
  assert.equal(signalButton.expanded, 'true');
  assert.equal(signalButton.textContent, '🙈 Cevabı gizle');
  vm.runInContext('signalReveal(signalButton)', context);
  assert.equal(signalButton.nextElementSibling.hidden, true);
  assert.equal(signalButton.expanded, 'false');
  assert.equal(signalButton.textContent, '👀 Cevabı göster');
  history.back();
  assert.match(app.innerHTML, /KAOM BRİÇ AKADEMİ/);
  history.forward();
  assert.match(app.innerHTML, /SORU-CEVAP/);
});

test('all beginner bidding slides are available in presentation order', () => {
  const { context, app } = application();
  const lessons = globalThis.BIDDING_LESSONS.groups[0].lessons;
  vm.runInContext("lessonTopics('beginner-bidding')", context);
  assert.equal((app.innerHTML.match(/onclick="lessonShow\('beginner-bidding'/g) || []).length, lessons.length);
  for (const lesson of lessons) {
    vm.runInContext(`lessonShow('beginner-bidding','${lesson.id}')`, context);
    assert.ok(app.innerHTML.replace(/<[^>]*>/g, '').includes(lesson.title), lesson.id);
    const images = lesson.source.flatMap(block => block.items).filter(item => item.type === 'image');
    for (const image of images.filter(item => item.pdfPage)) {
      assert.ok(app.innerHTML.includes(image.src), `${lesson.id}: ${image.src}`);
    }
    for (const image of images.filter(item => !item.pdfPage)) {
      assert.ok(!app.innerHTML.includes(image.src), `${lesson.id}: duplicate slide image`);
    }
    assert.equal((app.innerHTML.match(/<img src="content\/basic-bidding-images\//g) || []).length, lesson.pdfPage ? 1 : 0);
  }
});

test('beginner bidding notation is rendered as distinct coloured suit symbols', () => {
  const { context, app } = application();
  vm.runInContext("lessonShow('beginner-bidding','beginner-bidding-01')", context);
  const text = app.innerHTML.replace(/<[^>]*>/g, '');
  assert.match(text, /5\+ adet MAJÖR \(1♥ 1♠\)/);
  assert.match(text, /3\+ adet MİNÖR \(1♣ 1♦\)/);
  assert.match(text, /2♦♥♠, 3♣♦♥♠, 4♣♦♥♠/);
  assert.match(text, /1NT : dengeli/);
  for (const suit of ['s', 'r', 'd', 'c']) assert.match(app.innerHTML, new RegExp(`class="beginner-suit ${suit}"`));
  vm.runInContext("lessonShow('beginner-bidding','beginner-bidding-15')", context);
  const examples = app.innerHTML.replace(/<[^>]*>/g, '');
  assert.match(examples, /1♦ - 1♠;[\s\S]*2NT - 3♣/);
  assert.match(examples, /New Minor Forcing \(NmF\)/);
});

test('fit, balance and suit are grouped together while strength remains separate', () => {
  const { context, app } = application();
  vm.runInContext("lessonShow('beginner-bidding','beginner-bidding-10')", context);
  assert.match(app.innerHTML, /<p>FİT \(destek\)\s*\nDENGE \(NT\)\nRENK \(tekrarla veya yan renk\)<\/p>\s*<p>&amp; GÜÇ \?<\/p>/);
});

test('KAOM Style 2/1 lessons follow the PDF order and render suit symbols', () => {
  const { context, app } = application();
  const lessons = globalThis.KAOM_STYLE_21.lessons;
  assert.equal(lessons.length, 21);
  assert.match(lessons[12].title, /Rakibin NT sine Multi LANDY/);
  assert.match(lessons[20].title, /Rakip araya girince GF ve nF/);
  for (const lesson of lessons) {
    assert.ok(lesson.source.length, lesson.id);
    assert.ok(lesson.groups.length, lesson.id);
    assert.ok(lesson.groups.every(group => group.label), `${lesson.id}: every group is labeled`);
    const sourceWords = texts => texts.flatMap(text =>
      text.match(/[\p{L}\p{N}]+|[♠♥♦♣]/gu) || [],
    ).sort();
    assert.deepEqual(
      sourceWords(lesson.groups.flatMap(group => group.paragraphs)),
      sourceWords(lesson.source),
      `${lesson.id}: groups preserve all source words and suit symbols`,
    );
    assert.doesNotMatch(lesson.title + lesson.source.join(''), /[\uF000-\uF8FF]/, lesson.id);
  }
  const lessonTwelve = lessons[11];
  assert.equal(lessonTwelve.groups.length, 10);
  assert.ok(lessonTwelve.groups.some(group => group.label === '1♦–2♥: Reverse Flannery'));
  assert.ok(lessonTwelve.groups.some(group => group.label === 'Kuvvetli devam konuşmaları'));
  const lessonThirteen = lessons[12];
  assert.equal(lessonThirteen.groups.length, 9);
  const twoDiamondInterference = lessonThirteen.groups.find(group =>
    group.label === 'İlk yerden 2♦: en az 6 kartlı bir majör');
  const doubledDiamondOpening = lessonThirteen.groups.find(group =>
    group.label === '2♦ üzerine kontr: Pass, XX veya 2M');
  const twoNotrumpInterference = lessonThirteen.groups.find(group =>
    group.label === 'İlk yerden 2NT: minörler');
  assert.ok(twoDiamondInterference.paragraphs.some(text => text.includes('1NT ye 2♦ uzun')));
  assert.ok(doubledDiamondOpening.paragraphs.some(text => text.includes('Pass →Karolar to play')));
  assert.ok(doubledDiamondOpening.paragraphs.some(text => text.includes('XX → P/C')));
  assert.ok(doubledDiamondOpening.paragraphs.some(text => text.includes('2M →to play')));
  assert.ok(twoNotrumpInterference.paragraphs.some(text => text.includes('1NT ye direk 2NT')));
  assert.ok(!doubledDiamondOpening.paragraphs.some(text => text.includes('direk 2NT')));
  const lessonFourteen = lessons[13];
  const optionA = lessonFourteen.groups.find(group => group.label === 'a) Seçeneği');
  const optionB = lessonFourteen.groups.find(group => group.label === 'b) Seçeneği');
  assert.ok(optionA);
  assert.ok(optionB);
  assert.ok(optionA.paragraphs.some(text => text.includes('1NT – DBL – RDBL')));
  assert.ok(optionA.paragraphs.some(text => text.includes('2♦ = D')));
  assert.ok(optionB.paragraphs.some(text => text.includes('1NT – DBL – pas – pas')));
  assert.ok(lessonFourteen.groups.indexOf(optionB) === lessonFourteen.groups.indexOf(optionA) + 1);
  const lessonSixteen = lessons[15];
  assert.equal(lessonSixteen.groups.length, 10);
  const sixteenLabels = lessonSixteen.groups.map(group => group.label);
  assert.ok(sixteenLabels.includes('2M–2NT: açıcının elini sorgulama'));
  assert.ok(sixteenLabels.includes('2♥–2♠: 1 tur forcing'));
  assert.ok(sixteenLabels.includes('Açanın 3♣/3♦ cevabı ve devamı'));
  assert.ok(sixteenLabels.includes('2♥/2♠ açışına kontr gelirse'));
  assert.ok(sixteenLabels.includes('2♥/2♠ açışına rakip araya girerse'));
  const minorOpenerContinuation = lessonSixteen.groups.find(group =>
    group.label === 'Açanın devamı: minör desteği ve dağılım');
  const doubledOpening = lessonSixteen.groups.find(group =>
    group.label === '2♥/2♠ açışına kontr gelirse');
  const opponentIntervention = lessonSixteen.groups.find(group =>
    group.label === '2♥/2♠ açışına rakip araya girerse');
  assert.ok(minorOpenerContinuation.paragraphs.some(text => text.includes('4maj')));
  assert.ok(doubledOpening.paragraphs.some(text => text.includes('SOS 5-4-4')));
  assert.ok(opponentIntervention.paragraphs.some(text => text.includes('ceza')));
  assert.ok(lessons[4].groups.some(group => group.label === 'Smolen örneği: 6♠–4♥'));
  assert.ok(lessons[4].groups.some(group => group.label === 'Smolen örneği: 4♠–6♥'));
  const firstTwoOverOne = lessons[3].groups.find(group =>
    group.label === '1♥–2♣: açanın devamları');
  assert.ok(firstTwoOverOne.paragraphs.includes('1♥-2♣ (3+)'));
  assert.ok(firstTwoOverOne.paragraphs.some(text => text.startsWith('2♥;5+♥')));
  assert.ok(lessons[6].groups.some(group => group.label === '2♦–3♣: açanın devamları'));
  assert.ok(lessons[6].groups.some(group => group.label === '2♦–3♦: açanın devamları'));
  assert.equal(lessons[14].groups.length, 10);
  assert.ok(lessons[14].groups.every(group => group.label.startsWith('2♦ Multi')));
  assert.ok(lessons[18].groups.some(group => group.label.startsWith('(3♦)–P–P–4♣')));
  assert.ok(lessons[18].groups.some(group => group.label.startsWith('(3♣)–P–P–4♦')));
  assert.equal(lessons[19].groups.length, 2);
  assert.ok(lessons[20].groups.some(group => group.label.includes('2NT: fitsiz davet')));
  const firstHand = lessons[0].groups.find(group => group.paragraphs.includes('1♠ - 1NT'));
  assert.ok(firstHand.paragraphs.includes('2x – 2♠ ; 5-7 p fitli el ya da 2443 tarz bir el de olabilir'));
  const secondHand = lessons[0].groups.find(group => group.paragraphs.includes('1♥-3♥'));
  assert.ok(secondHand.paragraphs.some(text => text.startsWith('3♠-3NT;pik tek')));
  const firstNotrump = globalThis.KAOM_STYLE_21.lessons[4].groups.find(
    group => group.paragraphs.includes('1NT-2♣'),
  );
  assert.ok(firstNotrump.paragraphs.includes('2♥-2♠; 4lü pik davet'));
  const balanced1819 = globalThis.KAOM_STYLE_21.lessons[8];
  assert.equal(balanced1819.groups[1].paragraphs[0], '1M-1NT');
  for (const call of ['1♥- 1NT', '2NT- 3♦; xfer', '1♠- 1NT',
    '2NT- 3♣; stayman', '3♠; 3NT’ye xfer (3NT ‘ye', '4m minör KK sorusu)']) {
    assert.ok(balanced1819.groups[1].paragraphs.includes(call), call);
  }
  assert.equal(balanced1819.groups.length, 5);
  assert.ok(balanced1819.groups[4].paragraphs.includes('3♥; 4lü kör'));
  const nmf = lessons[2].groups.find(group => group.paragraphs.includes('1♦ - 1♠;'));
  assert.ok(nmf.paragraphs.includes('1N - 2♣ NmF'));
  assert.ok(lessons[2].source.some(text => text.includes('2NT ye pass geçeceğini')));
  vm.runInContext("lessonTopics('kaom-style-21')", context);
  assert.equal((app.innerHTML.match(/onclick="lessonShow\('kaom-style-21'/g) || []).length, 21);
  assert.match(app.innerHTML, /KAOM Özel Anlaşmalar/);
  assert.doesNotMatch(app.innerHTML, /Mayıs 2026 notlarındaki konu sırasını izleyin|style21-suits/);
  vm.runInContext("lessonShow('kaom-style-21','kaom-style21-07')", context);
  assert.match(app.innerHTML.replace(/<[^>]*>/g, ''), /5\+♥-4♠ 11-16/);
  assert.match(app.innerHTML, /class="style21-suit r">♥<\/span>/);
  assert.match(app.innerHTML, /class="style21-suit s">♠<\/span>/);
  vm.runInContext("lessonShow('kaom-style-21','kaom-style21-01')", context);
  const firstExample = app.innerHTML.match(/<div class="style21-group example">([\s\S]*?)<\/div>/);
  assert.ok(firstExample);
  const firstExampleText = firstExample[1].replace(/<[^>]*>/g, '');
  assert.match(firstExampleText, /1♠ - 1NT/);
  assert.match(firstExampleText, /2x – 2♠ ; 5-7 p fitli el ya da 2443 tarz bir el de olabilir/);
});

test('the requested attribution appears on both main and test menus', () => {
  const { context, app } = application();
  const attribution = 'Testlerdeki örnekler Winning Card Play - Hugh Kelsey(1979) , Çalışma Sayfalarındaki örnekler Rodwell Files - Eric Rodwell(2011) kitaplarından alınmıştır. Tuncay ALTUN-2027';
  assert.ok(app.innerHTML.includes(attribution));
  vm.runInContext('testsHome()', context);
  assert.ok(app.innerHTML.includes(attribution));
});

test('resetting tests keeps other stored progress', () => {
  const { context, storage } = application({ '1-a': 1, '2-1': 0, 'lesson:example': 1 });
  vm.runInContext("rst({dataset:{s:'1'}})", context);
  assert.deepEqual(JSON.parse(storage.value), { 'lesson:example': 1 });
});

test('advanced topics show all sections and exercises hide their answers', () => {
  const { context, app } = application();
  for (const group of globalThis.BRIDGE_LESSONS.groups) {
    vm.runInContext(`lessonTopics('${group.id}')`, context);
    const list = app.innerHTML;
    for (const lesson of group.lessons) {
      assert.ok(list.includes(lesson.id), lesson.id);
      vm.runInContext(`lessonShow('${group.id}','${lesson.id}')`, context);
      assert.ok(app.innerHTML.includes('← Konular'), lesson.id);
      if (lesson.exercise) {
        assert.match(app.innerHTML, /Cevabı göster/, lesson.id);
        for (const block of lesson.source.filter(b => lesson.exercise.answerParagraphs.includes(b.sourceParagraph))) {
          for (const item of block.items.filter(i => i.type === 'image')) {
            assert.ok(!app.innerHTML.includes(item.src), `${lesson.id} must not reveal ${item.src}`);
          }
        }
      }
    }
  }
});
