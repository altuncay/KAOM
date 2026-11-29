const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const html = fs.readFileSync('index.html', 'utf8');
const source = html.slice(html.indexOf('function auctionLayout('), html.indexOf('function bidTable('));
const auctionLayout = vm.runInNewContext(`${source}; auctionLayout`);
const layout = rows => JSON.parse(JSON.stringify(auctionLayout(rows)));
const data = JSON.parse(html.slice(html.indexOf('const D=') + 8, html.indexOf(';\nconst TN=')));

test('S opening and subsequent W call appear on consecutive rows', () => {
  const { grid, warnings } = layout([
    ['', '', '1♠', 'Pass'],
    ['2♠', 'Pass', '4♠', 'Pass'],
    ['Pass', 'Pass', '', '']
  ]);
  assert.deepEqual(grid, [
    ['', '', '', '1♠'],
    ['Pass', '2♠', 'Pass', '4♠'],
    ['Pass', 'Pass', 'Pass', '']
  ]);
  assert.deepEqual(warnings, []);
});

test('a W opening starts at the left of the first row', () => {
  const { grid } = layout([
    ['', '', '', '1♣'],
    ['Pass', 'Pass', 'Pass', '']
  ]);
  assert.deepEqual(grid, [['1♣', 'Pass', 'Pass', 'Pass']]);
});

test('missing calls and incomplete auctions are not silently invented', () => {
  const { grid, warnings } = layout([['1♣', '', '1♥', 'Pass']]);
  assert.equal(grid[0][2], '?');
  assert.equal(warnings.length, 2);
});

test('calls after three passes are not displayed and are reported', () => {
  const { grid, warnings } = layout([
    ['1♣', 'Pass', 'Pass', 'Pass'],
    ['Pass', '', '', '']
  ]);
  assert.deepEqual(grid, [['', '1♣', 'Pass', 'Pass'], ['Pass', '', '', '']]);
  assert.equal(warnings.length, 1);
});

test('opening lead questions C and G have complete corrected auctions', () => {
  for (const n of ['c', 'g']) {
    const q = data.find(q => q.t === '1' && q.n === n);
    const { grid, warnings } = layout(q.bids);
    assert.deepEqual(warnings, [], n);
    const calls = grid.flat().filter(Boolean);
    assert.deepEqual(calls.slice(-3), ['Pass', 'Pass', 'Pass'], n);
    assert.ok(!calls.includes('?'), n);
  }
  assert.equal(data.find(q => q.t === '1' && q.n === 'c').bids[0][3], 'Pass');
  assert.deepEqual(data.find(q => q.t === '1' && q.n === 'g').bids[3], ['Pass', 'Pass', '', '']);
});

test('all source auctions preserve their original calls up to auction end', () => {
  for (const q of data.filter(q => q.bids && q.bids.length)) {
    const calls = q.bids.flat();
    const first = calls.findIndex(Boolean);
    const last = calls.findLastIndex(Boolean);
    const { grid } = layout(q.bids);
    const displayed = grid.flat().filter(Boolean);
    assert.deepEqual(displayed, calls.slice(first, first + displayed.length).map(c => c || '?'), `${q.t}-${q.n}`);
    assert.ok(first <= last, `${q.t}-${q.n}`);
  }
});
