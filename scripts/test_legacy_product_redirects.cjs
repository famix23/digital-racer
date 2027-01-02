/* Test Cloudflare legacy query URL canonicalization without network access. */
const assert = require('node:assert/strict');
const path = require('node:path');
const fs = require('node:fs');

async function main() {
  const root = path.resolve(__dirname, '..');
  const manifestJSON = fs.readFileSync(path.join(root, 'p/index.json'), 'utf8');
  const manifest = Object.freeze(JSON.parse(manifestJSON).map(row => Object.freeze(row)));
  // The asset fixture is identical for every request. Use real Response.json()
  // for the first regular redirect and all focused alias/fallback probes, but
  // reuse the immutable parsed fixture in the exhaustive per-title loop. Every
  // title still invokes the actual worker and asserts status and location.
  let reuseParsedFixture = false;
  const { default: worker, canonicalProductRoute } = await import('../src/worker.mjs');
  const canonicalURL = value => 'https://www.digitalracer.store' + value;
  const assetCalls = [];
  const env = {
    ASSETS: {
      async fetch(request) {
        const u = new URL(request.url);
        assetCalls.push(u.pathname);
        if (u.pathname === '/p/index.json') {
          if (reuseParsedFixture) {
            return { ok: true, status: 200, json: async () => manifest };
          }
          return new Response(manifestJSON, { status: 200, headers: { 'Content-Type': 'application/json' } });
        }
        return new Response('Generic product fallback', { status: 200, headers: { 'Content-Type': 'text/html' } });
      }
    }
  };
  const { thumbnailTargets } = await import('../scripts/legacy-thumbnails.mjs');
  const { default: thumbnails } = await import('../src/legacy-thumbnail-targets.mjs');
  const { default: packed } = await import('../src/catalog-bundle-index.mjs');
  const catalog = JSON.parse(fs.readFileSync(path.join(root, 'assets/catalog-index.json'), 'utf8'));
  const targets = thumbnailTargets(catalog, packed);
  assert.ok(Object.keys(targets).length > 0);
  const config = fs.readFileSync(path.join(root, 'wrangler.jsonc'), 'utf8');
  assert.ok(config.includes('"/images/optimized/*"'));
  Object.assign(thumbnails, targets);
  let redirects = 0;
  for (const [key, [sizes, target]] of Object.entries(targets)) {
    assert.match(key, /^[a-f0-9]{20}$/);
    assert.ok(target.startsWith('/images/uploads/'));
    for (const width of sizes) {
      const source = canonicalURL('/images/optimized/' + key + '-' + width + '.webp?ref=old');
      const response = await worker.fetch(new Request(source), env);
      assert.equal(response.status, 301);
      assert.equal(response.headers.get('Location'), canonicalURL(target));
      redirects++;
    }
  }
  const [key, [sizes, dest]] = Object.entries(targets)[0];
  const src = canonicalURL('/images/optimized/' + key + '-' + sizes[0] + '.webp');
  const head = await worker.fetch(new Request(src, {method: 'HEAD'}), env);
  assert.equal(head.status, 301);
  assert.equal(head.headers.get('Location'), canonicalURL(dest));
  assert.equal(assetCalls.length, 0);
  for (const request of [
    new Request(src, {method: 'POST'}),
    new Request(src.replace(key, '00000000000000000000')),
    new Request(src.replace('-' + sizes[0], '-800')),
    new Request(src + '.html'),
  ]) {
    const fallback = await worker.fetch(request, env);
    assert.equal(fallback.headers.get('Location'), null);
  }
  assert.equal(assetCalls.length, 4);
  assetCalls.length = 0;
  assert.deepEqual(thumbnailTargets([], {}), {});
  assert.deepEqual(thumbnailTargets([{thumbnail: dest}], {[decodeURI(dest)]: [0,0,1,1,'0'.repeat(64)]}), {});
  console.log('Passed: ' + redirects + ' exact legacy thumbnail redirects and safe fallbacks.');
  const get = url => worker.fetch(new Request(url), env);
  const rootURL = 'https://www.digitalracer.store';
  const titles = new Map();
  for (const entry of manifest) {
    const list = titles.get(entry.title) ?? [];
    list.push(entry);
    titles.set(entry.title, list);
  }
  let unique = 0;
  for (const [title, entries] of titles) {
    const route = canonicalProductRoute(title, manifest);
    if (entries.length > 1) {
      assert.equal(route, null, 'Ambiguous titles must not redirect');
      continue;
    }
    assert.equal(route, entries[0].url, 'Product manifest must be the source of canonical URLs');
    reuseParsedFixture = unique > 0;
    const r = await get(rootURL + '/product?item=' + encodeURIComponent(title));
    assert.equal(r.status, 301, title);
    assert.equal(r.headers.get('location'), canonicalURL(route), title);
    unique++;
  }
  reuseParsedFixture = false;
  const aliasCases = [
    ['X ULTIMATES 👑 ANUKHARA X-SUIT (⭐⭐⭐) ❄️ M416 ROARING IMMOLATION MAXX + UMP ANIVERSARRY COMBO (2x LOOT CRATE) 🏎️ LOTUS EMIRA SPORTS',
     '/p/pubg-mobile-account-anukhara-x-suit-3-m416-roaring-immolation-max/'],
    ['( Karambit ) And ( Nine-Tails ) 2 In One Deal 🔥pubg mobile card collection',
     '/p/pubg-mobile-karambit-nine-tails-card-bundle-2-in-1-deal-instant/'],
    ['Near to 98 Collection Account World Top 100 Account | Most Rarest Inventory every ||',
     '/p/pubg-mobile-world-top-100-account-near-98-collection-13-maxed-x-suits/'],
  ];
  for (const [title, route] of aliasCases) {
    assert.ok(manifest.some(row => row.url === route), 'Old title destination must exist: ' + title);
    for (const originalRoute of ['/product', '/product.html']) {
      const response = await get(rootURL + originalRoute + '?item=' + encodeURIComponent(title));
      assert.equal(response.status, 301);
      assert.equal(response.headers.get('location'), canonicalURL(route));
    }
  }
  const spacingCases = [
    ['WEDDING DRESS • X-SUIT (5-STAR) • M416 FOOL x AKM PULSING (MAX )06/300 MYTHIC FASHION • 43x GUN-LAB • 22x EXTRA MYTHICS • GOLDEN MIDAS TOUCH • 4x MYTHIC LOBBIE',
     '/p/wedding-dress-x-suit-5-star-m416-fool-x-akm-pulsing-max-06-300-mythic/'],
    ['Karambit Blazing Sun Card Instant Delivery Just We Need To Add Each Other As A Friend',
     '/p/karambit-blazing-sun-card-instant-delivery-just-we-need-to-add-each/'],
  ];
  for (const [title, route] of spacingCases) {
    const target = manifest.find(row => row.url === route);
    if (!target) {
      // A future withdrawal must not resurrect or redirect the old query.
      assert.equal(canonicalProductRoute(title, manifest), null);
      continue;
    }
    assert.equal(target.title.trim().replace(/\s+/g, ' '), title);
    for (const originalRoute of ['/product', '/product.html']) {
      const response = await get(rootURL + originalRoute + '?item=' + encodeURIComponent(title));
      assert.equal(response.status, 301);
      assert.equal(response.headers.get('location'), canonicalURL(route));
    }
  }
  const spaced = [
    {title: 'Rare  Card', url: '/p/rare-card-one/'},
    {title: 'Rare   Card', url: '/p/rare-card-two/'},
  ];
  assert.equal(canonicalProductRoute('Rare Card', spaced), null, 'Whitespace collisions cannot choose an item');
  assert.equal(canonicalProductRoute('Rare  Card', spaced), '/p/rare-card-one/', 'Exact match wins');
  assert.equal(canonicalProductRoute('rare Card', spaced), null, 'Case and spelling are not normalized');
  assert.equal(canonicalProductRoute('Rare Card', [{title: 'Rare  Card', url: 'https://evil.example'}]), null);
  for (const uri of ['/product', '/product.html?item=Not%20a%20real%20listing', '/catalog']) {
    const response = await get(rootURL + uri);
    assert.equal(response.status, 200, 'Unknown/non-product requests retain asset behavior');
  }
  // Custom route must resolve to the HTML asset even with tracking parameters.
  for (const uri of ['/dropzone/', '/dropzone', '/dropzone/?utm_source=chatgpt.com', '/speed-drift/', '/speed-drift']) {
    const n = assetCalls.length;
    const response = await get(rootURL + uri);
    assert.equal(response.status, 200, 'Speed Drift route must return the landing page');
    assert.equal(assetCalls[n], '/dropzone/', 'Speed Drift must fetch the canonical directory index');
  }
  const wrangler = fs.readFileSync(path.join(root, 'wrangler.jsonc'), 'utf8');
  assert.ok(wrangler.includes('"/dropzone/*"') && wrangler.includes('"/speed-drift/*"'),
            'Worker must be first for Speed Drift routes');
  assert.equal(canonicalProductRoute('__unknown__', manifest), null);
  assert.equal(canonicalProductRoute(manifest[0].title, [{title: manifest[0].title, url: 'https://evil.example'}]), null);
  assert.ok(assetCalls.includes('/product.html') && assetCalls.includes('/p/index.json'));
  console.log('Passed: ' + unique + ' unique canonical title redirects, 3 renamed-title aliases, safe fallbacks and no open redirects.');
}
main().catch(err => { console.error(err); process.exitCode = 1; });
