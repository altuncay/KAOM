const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
require('../content/bridge-lessons.js');

const html = fs.readFileSync('index.html', 'utf8');
const script = html.slice(html.lastIndexOf('<script>') + 8, html.lastIndexOf('</script>'));

function application(initialState = {}) {
  const app = { innerHTML: '' };
  const storage = { value: JSON.stringify(initialState), getItem() { return this.value; }, setItem(k, v) { this.value = v; } };
  const context = vm.createContext({
    document: { getElementById: () => app }, localStorage: storage, navigator: {},
    BRIDGE_LESSONS: globalThis.BRIDGE_LESSONS,
    scrollTo() {}, addEventListener() {}, setTimeout() {},
  });
  vm.runInContext(script, context);
  return { context, app, storage };
}

test('home presents the three academy areas and keeps tests accessible', () => {
  const { context, app } = application({ '1-a': 1 });
  assert.match(app.innerHTML, /KAOM BRİÇ AKADEMİ/);
  assert.match(app.innerHTML, /Defans Testleri/);
  assert.match(app.innerHTML, /Defans · İleri Düzey/);
  assert.match(app.innerHTML, /Yer Oyunu · İleri Düzey/);
  vm.runInContext('testsHome()', context);
  assert.match(app.innerHTML, /129 soru/);
  assert.match(app.innerHTML, /1 bildim/);
  vm.runInContext("openT('1')", context);
  assert.match(app.innerHTML, /onclick="testsHome\(\)"/);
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
