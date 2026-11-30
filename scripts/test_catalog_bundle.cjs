const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const { resolve } = require('node:path');

async function test() {
  const { default: entries } = await import('../src/catalog-bundle-index.mjs');
  const { serveCatalogBundle } = await import('../src/catalog-bundle.mjs');
  const assets = {
    async fetch(request) {
      const bytes = await fs.readFile(resolve('.' + new URL(request.url).pathname));
      if (!this.range) return new Response(bytes);
      const bounds = /^bytes=(\d+)-(\d+)$/.exec(request.headers.get('Range'));
      return new Response(bytes.subarray(Number(bounds[1]), Number(bounds[2]) + 1), {status: 206});
    },
  };
  const get = path => new Request('https://www.digitalracer.store' + path);
  assert.equal(await serveCatalogBundle(get('/p/nonexistent/'), assets), null);
  assert.equal((await serveCatalogBundle(get('/assets/catalog-packs/catalog-0.bin'), assets)).status, 404);
  for (const url of Object.keys(entries)) {
    const page = url.startsWith('/p/');
    const expected = await fs.readFile(resolve('.' + url + (page ? 'index.html' : '')));
    assets.range = !assets.range;
    const response = await serveCatalogBundle(get(url), assets);
    assert.equal(response.status, 200);
    assert.deepEqual(Buffer.from(await response.arrayBuffer()), expected);
    if (page) assert.equal((await serveCatalogBundle(get(url + 'index.html'), assets)).status, 301);
    const head = await serveCatalogBundle(new Request(get(url), {method:'HEAD'}), assets);
    assert.equal(Number(head.headers.get('Content-Length')), expected.length);
    assert.equal((await head.arrayBuffer()).byteLength, 0);
  }
  console.log('Verified catalog bundle routes:', Object.keys(entries).length);
}
test().catch(error => {console.error(error); process.exitCode = 1;});
