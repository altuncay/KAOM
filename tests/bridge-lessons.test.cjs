const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');

require('../content/bridge-lessons.js');
const data = globalThis.BRIDGE_LESSONS;
const root = path.join(__dirname, '..');

test('all sections and source blocks are ordered and navigable', () => {
  const lessons = data.groups.flatMap(group => group.lessons);
  assert.deepEqual(data.groups.map(group => group.id), ['defense', 'declarer']);
  assert.deepEqual(data.groups.map(group => group.lessons.length), [16, 10]);
  assert.equal(lessons.length, data.counts.lessons);
  assert.equal(new Set(lessons.map(lesson => lesson.id)).size, lessons.length);
  for (const lesson of lessons) {
    if (lesson.parentId) {
      assert.ok(lessons.some(parent => parent.id === lesson.parentId));
    }
    let last = lesson.sourceParagraph;
    for (const block of lesson.source) {
      assert.ok(block.sourceParagraph > last);
      last = block.sourceParagraph;
      assert.ok(Array.isArray(block.items));
    }
  }
  assert.deepEqual(lessons.filter(lesson => lesson.parentId).map(lesson => lesson.sourceLabel),
    ['a)', 'b)', 'c)', 'd)']);
  assert.equal(lessons.filter(lesson => lesson.title === 'Tehlikeli rakibe el vermemek için.').length, 2);
});

test('every embedded image exists and matches the extracted source bytes', () => {
  const images = data.groups.flatMap(g => g.lessons).flatMap(l => l.source)
    .flatMap(block => block.items).filter(item => item.type === 'image');
  assert.equal(images.length, data.counts.imageOccurrences);
  assert.equal(new Set(images.map(image => image.src)).size, data.counts.uniqueImages);
  for (const image of images) {
    assert.match(image.src, /^content\/bridge-images\/image\d+\.(png|jpeg)$/);
    const bytes = fs.readFileSync(path.join(root, image.src));
    assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'), image.sha256);
    assert.ok(image.widthEmu > 0 && image.heightEmu > 0);
  }
});

test('exercise questions and source answers have distinct ordered references', () => {
  const lessons = data.groups.flatMap(group => group.lessons);
  const exercises = lessons.filter(lesson => lesson.exercise);
  assert.equal(exercises.length, data.counts.exercises);
  assert.equal(lessons.filter(lesson => lesson.exerciseStatus === 'study_only').length, data.counts.studyOnly);
  for (const lesson of lessons) {
    const blocks = new Set(lesson.source.map(block => block.sourceParagraph));
    assert.ok(lesson.exerciseNote);
    for (const number of lesson.introParagraphs) assert.ok(blocks.has(number));
    assert.deepEqual(lesson.introParagraphs, [...new Set(lesson.introParagraphs)].sort((a, b) => a - b));
    assert.equal(lesson.exerciseStatus, lesson.exercise ? 'source_question' : 'study_only');
  }
  for (const lesson of exercises) {
    const { questionParagraphs, answerParagraphs } = lesson.exercise;
    assert.deepEqual(lesson.exercise.introParagraphs, lesson.introParagraphs);
    const blocks = new Map(lesson.source.map(block => [block.sourceParagraph, block]));
    assert.ok(questionParagraphs.length && answerParagraphs.length);
    assert.ok(Math.max(...questionParagraphs) < Math.min(...answerParagraphs));
    for (const number of [...questionParagraphs, ...answerParagraphs]) assert.ok(blocks.has(number));
    assert.ok(questionParagraphs.some(number =>
      blocks.get(number).items.some(item => item.type === 'text' && item.text.includes('?'))));
    if (lesson.introParagraphs.length) {
      assert.ok(Math.max(...lesson.introParagraphs) < Math.min(...questionParagraphs));
    }
    assert.equal(lesson.exercise.reviewRequired, true);
  }
});

test('question-stage selections avoid known full deals and direct solution hints', () => {
  const lessons = data.groups.flatMap(group => group.lessons);
  const forbidden = new Set([
    'image12.jpeg', 'image21.jpeg', 'image27.png', 'image30.png',
    'image32.png', 'image33.png', 'image34.png', 'image36.png', 'image39.png',
    'image49.png', 'image50.png', 'image52.png', 'image65.png', 'image73.png', 'image74.png',
  ]);
  for (const lesson of lessons.filter(item => item.exercise)) {
    const beforeAnswer = new Set([...lesson.introParagraphs, ...lesson.exercise.questionParagraphs]);
    for (const block of lesson.source.filter(item => beforeAnswer.has(item.sourceParagraph))) {
      for (const item of block.items.filter(item => item.type === 'image')) {
        assert.ok(!forbidden.has(path.basename(item.src)), `${lesson.id}: ${item.src}`);
      }
    }
  }
  const lead = lessons.find(lesson => lesson.id === 'defense-180');
  assert.ok(lead.exercise.questionParagraphs.includes(182), 'auction diagram belongs with question');
  assert.ok(!lead.introParagraphs.includes(181), 'Qxx rule reveals the lead');
  const safeHand = lessons.find(lesson => lesson.id === 'declarer-374');
  assert.ok(!safeHand.introParagraphs.includes(375), 'worked method reveals the answer');
  assert.ok(safeHand.exercise.answerParagraphs.includes(381) &&
    safeHand.exercise.answerParagraphs.includes(382), 'hints stay hidden');
});
