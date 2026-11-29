const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');

const html = fs.readFileSync('index.html', 'utf8');
const data = JSON.parse(html.slice(html.indexOf('const D=') + 8, html.indexOf(';\nconst TN=')));

test('all twenty third-hand answers are present in East’s cards', () => {
  const expected = ['10', '8', 'J', '10', 'Q', '10', '9', '10', 'K', 'Q', 'Q', 'K', 'K', '8', '2', 'Q', 'A', '7', '6', '4'];
  const questions = data.filter(q => q.t === '2');
  assert.equal(questions.length, 20);
  for (const [i, answer] of expected.entries()) {
    const q = questions.find(q => q.n === String(i + 1));
    assert.ok(q, `Question ${i + 1} exists`);
    assert.equal(q.answer, answer, `Question ${i + 1}`);
    assert.ok(q.east.some(card => card.c === answer), `Question ${i + 1} contains the answer`);
  }
});

test('provided explanations are attached to the appropriate questions', () => {
  const questions = data.filter(q => q.t === '2');
  for (const n of ['14', '15', '18', '19', '20']) {
    assert.ok(questions.find(q => q.n === n).explanation, `Question ${n}`);
  }
});
