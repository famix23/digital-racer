/* Mobile UX regression checks without dependencies: preserve crawlable HTML,
   keep catalog pagination accessible, retain working deep links and responsive CSS. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '..');
const read = p => fs.readFileSync(path.join(root,p), 'utf8');
const home = read('index.html');
const catalog = read('catalog.html');
const css = read('assets/mobile-shopping.css');
const helper = read('assets/storefront.js');
const template = read('scripts/shop_template.html.txt');
const inventoryJson = JSON.parse(read('inventory.json'));
const inventory = Array.isArray(inventoryJson) ? inventoryJson : inventoryJson.items;
const manifest = JSON.parse(read('p/index.json'));
assert.equal(inventory.length, manifest.length, 'Catalog and product manifest must match.');
assert.ok(home.includes('/assets/mobile-shopping.css') && catalog.includes('/assets/mobile-shopping.css'), 'Mobile stylesheet missing.');
assert.ok(home.includes('class="dr-shop-categories"'), 'Category shopping shortcuts missing.');
assert.ok(css.includes('header .hero-ctas{display:none;'), 'Mobile hero duplicates must be hidden.');
assert.ok(css.includes('.dr-shop-tile{min-height:50px'), 'Category tap targets must remain generous.');
assert.ok(css.includes('body > nav'), 'Main mobile navigation must not target nested category navigation.');
assert.match(css,
  /@media\s*\(max-width:\s*850px\)\s*\{\s*body\s*>\s*nav\s*\{\s*position:\s*relative;\s*top:\s*auto;/,
  'On phones, the two-row site header must scroll away to make room for products.');
assert.match(css,
  /\.catalog-container\s*>\s*nav\.catalog-directory-links\s*\{\s*position:\s*static;\s*top:\s*auto;\s*z-index:\s*auto;/,
  'Catalog directory navigation must not inherit the sticky global nav rule or cover product cards.');
assert.ok(catalog.includes('nav class="catalog-directory-links"'),
  'Catalog directory scroll regression test requires its exact nav element.');
assert.ok(css.includes('@media(max-width:350px)'), 'Small phone breakpoint missing.');
assert.ok(css.includes('prefers-reduced-motion'), 'Reduced-motion support missing.');
assert.ok(catalog.includes('<details class="catalog-safety"'), 'Buyer tips should be optional, not above all products.');
assert.ok(catalog.includes('<button class="catalog-load-more" id="catalog-load-more" type="button" aria-controls="full-catalog">'), 'Accessible show-more control missing.');
assert.ok(catalog.includes('catalogBatchSize = window.matchMedia'), 'Viewport-aware batch sizing missing.');
assert.ok(catalog.includes("fetch('/assets/catalog-index.json')") && catalog.includes("fetch('/assets/catalog-search.json')"), 'Compact interactive catalog feeds missing.');
assert.ok(!catalog.includes("fetch('/inventory.json')") && !catalog.includes("fetch('/p/index.json')"), 'Mobile catalog must not download full inventory or product manifest on entry.');
assert.ok(catalog.includes('class="catalog-directory-links"'), 'HTML-accessible category directories missing.');
assert.ok(catalog.includes('function appendCatalogBatch()'), 'Catalog incremental rendering missing.');
assert.ok(catalog.includes("grid.insertAdjacentHTML('beforeend'"), 'Next batch must append cards, not destroy previous cards.');
assert.ok(catalog.includes('filteredProducts = result;') && catalog.includes('renderedCount = 0;'), 'Filters must reset pagination.');
assert.ok(catalog.includes('loadWrap.hidden = renderedCount >= total;'), 'Show more must disappear when all products are shown.');
assert.ok(catalog.includes('keeping pre-rendered product cards'), 'Failed requests must not wipe crawlable catalog cards.');
const staticGrid = catalog.split('<!-- SEO:GRID:catalog:BEGIN -->')[1].split('<!-- SEO:GRID:catalog:END -->')[0];
const htmlCards = [...staticGrid.matchAll(/class="product-card item-card" data-category="([^"]+)"/g)];
assert.equal(htmlCards.length, Math.min(24, inventory.length), 'Keep a compact crawlable preview; full product URLs remain linked from category directories.');
const linksAcrossHubs = new Set();
for(const hub of JSON.parse(read('content/shop-hubs.json'))){
  const base = 'shop/'+hub.slug+'/';
  const first = read(base+'index.html');
  const pages = [first];
  for (const match of first.matchAll(/href="(\/shop\/[^"]+\/page\/\d+\/)"/g)) {
    pages.push(read(match[1].slice(1)+'index.html'));
  }
  for (const html of pages) for(const match of html.matchAll(/href="(\/p\/[^\"]+\/)"/g)) linksAcrossHubs.add(match[1]);
}
assert.equal(manifest.filter(p=>linksAcrossHubs.has(p.url)).length, inventory.length, 'Every listing must remain linked from crawlable shop directories.');
assert.ok(helper.includes("window.location.pathname") && helper.includes('/assets/mobile-shopping.css'), 'Generated product pages must receive progressive mobile styling.');
assert.ok(template.includes('@media(max-width:750px)') && template.includes('listing-directory'), 'Responsive category landing page missing.');
for(const entry of manifest.slice(0,2).concat(manifest.slice(-2))){
  const productHTML = read(entry.url.slice(1)+'index.html');
  assert.ok(productHTML.includes('/assets/storefront.js'), 'Generated product page must load shared mobile enhancement script.');
}
const ferrari = read('p/pubg-mobile-listing-ferrari-car-card-available/index.html');
const titleAt = ferrari.indexOf('id="prod-title"');
const imageAt = ferrari.indexOf('id="prod-img-container"');
const priceAt = ferrari.indexOf('id="prod-price"');
const buyAt = ferrari.indexOf('id="buy-btn"');
const descAt = ferrari.indexOf('id="prod-desc"');
const buyerAt = ferrari.indexOf('id="before-order"');
const similarAt = ferrari.indexOf('id="browse-similar"');
assert.ok(titleAt > 0 && imageAt > titleAt, 'Product image must follow the H1 title.');
assert.ok(priceAt > imageAt && buyAt > priceAt, 'Price and Buy Now must follow the product image.');
assert.ok(descAt > buyAt, 'Description must follow the buy actions.');
assert.ok(buyerAt > descAt && similarAt > buyerAt, 'One buyer note and browse-similar links must follow the description.');
assert.equal((ferrari.match(/id="before-order"/g) || []).length, 1, 'Keep a single buyer note on the product page.');
assert.ok(!ferrari.includes('Before buying this listing'), 'Do not repeat the old pre-purchase warning box.');
assert.ok(!ferrari.includes('Before you order'), 'Do not keep the old above-the-fold warning heading.');
assert.ok(ferrari.includes('.dr-buyer-info, .dr-before-order { order: 5; }') || ferrari.includes('order: 5'), 'Mobile CSS must keep buyer notes after the product.');
const homeGrid = home.indexOf('id="grid-accounts"');
const homeSafety = home.indexOf('Player <span>Guides');
assert.ok(homeGrid > 0 && homeSafety > homeGrid, 'Homepage safety guides must stay below product listings.');
for (const hub of JSON.parse(read('content/shop-hubs.json'))) {
  const page = read('shop/' + hub.slug + '/index.html');
  const gridAt = page.indexOf('class="cards dr-shop-grid"');
  const faqAt = page.indexOf('class="dr-shop-faq"');
  const buyersAt = page.indexOf('class="dr-international-buyers"');
  assert.ok(gridAt > 0 && faqAt > gridAt && buyersAt > gridAt, hub.slug + ' must show products before FAQ and buyer notes.');
}
console.log('Passed mobile UX checks: responsive controls, mobile CSS, incremental catalog and all ' + inventory.length + ' crawlable product links.');
