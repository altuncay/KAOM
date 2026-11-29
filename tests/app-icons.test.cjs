const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');

test('home screen icons use valid PNGs at the declared sizes', () => {
  const manifest = JSON.parse(fs.readFileSync('manifest.webmanifest', 'utf8'));
  const icons = [...manifest.icons, { src: 'icon-180.png', sizes: '180x180' }];
  for (const icon of icons) {
    const bytes = fs.readFileSync(icon.src);
    const [width, height] = icon.sizes.split('x').map(Number);
    assert.equal(bytes.subarray(0, 8).toString('hex'), '89504e470d0a1a0a');
    assert.equal(bytes.readUInt32BE(16), width);
    assert.equal(bytes.readUInt32BE(20), height);
  }
  assert.equal(manifest.start_url, './');
  assert.equal(manifest.scope, './');
});
