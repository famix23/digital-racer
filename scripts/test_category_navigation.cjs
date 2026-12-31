/* Shop navigation regression checks: all category links lead to product filters. */
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const read = p => fs.readFileSync(path.resolve(__dirname, '..', p), 'utf8');
const home = read('index.html');
const catalog = read('catalog.html');
const hubs = JSON.parse(read('content/shop-hubs.json'));
const nav = home.match(/<section class="dr-shop-categories"[\s\S]*?<\/section>/);
assert.ok(nav, 'Missing premium shopping category navigation');
const hrefs = [...nav[0].matchAll(/class="dr-shop-tile" href="([^"]+)"/g)].map(m => m[1]);
assert.equal(hrefs.length, hubs.length, 'Unexpected number of shopping buttons');
for(const hub of hubs){
  const href = '/shop/' + hub.slug + '/';
  assert.ok(hrefs.includes(href), 'Bad category destination: ' + href);
  assert.ok(catalog.includes('data-filter="' + hub.category + '"'), 'Missing working catalog category button');
}
assert.ok(nav[0].includes('/shop/'), 'Shop buttons must navigate to canonical category hubs');
assert.ok(!catalog.includes('aria-label="Browse dedicated PUBG Mobile categories"'), 'Obsolete editorial links still displayed');
assert.ok(home.includes('/assets/category-nav.css') && catalog.includes('/assets/category-nav.css'), 'Missing category design');
assert.ok(catalog.includes("currentCategory = urlParams.get('category')"), 'Catalog should read deep-link category');
assert.ok(catalog.includes("allProducts.filter(p => p.category === currentCategory)"), 'Catalog must filter actual products');
const bentleyHub = read('shop/pubg-mobile-car-cards/index.html');
assert.ok(home.includes('class="dr-event-primary" href="/shop/pubg-mobile-car-cards/"'), 'Bentley launch banner must lead to its canonical, indexable shop hub, not a JS search URL');
assert.ok(bentleyHub.includes('November 20, 2026') && bentleyHub.includes('January 12, 2027'), 'Bentley event dates must be visible to international buyers');
assert.ok(bentleyHub.includes('rel="canonical" href="https://www.digitalracer.store/shop/pubg-mobile-car-cards/"'), 'Bentley shopping hub must retain its self-canonical');
const bentleyFeatured = bentleyHub.split('<div class="cards dr-shop-grid">')[1]?.split('<details class="listing-directory"')[0] || '';
const featuredCardTitles = [...bentleyFeatured.matchAll(/<a class="product-card" href="[^"]+">[\s\S]*?<strong class="prod-title">([^<]+)<\/strong>/g)].map(m => m[1]);
assert.equal(featuredCardTitles.length, 12, 'Keep twelve fast, real Bentley product cards visible without JS');
assert.ok(featuredCardTitles.every(t => /bentley/i.test(t)), 'Promoted hub must prioritize Bentley skins over other vehicle brands');
// Every buyer-facing funnel must have a direct WhatsApp option; no checkout steps required.
const waNumber = 'https://wa.me/923454342911?text=';
assert.ok(home.includes('class="dr-event-secondary dr-whatsapp-conversion" href="' + waNumber), 'Bentley hero must offer immediate WhatsApp contact');
assert.ok(home.includes('keeping crawlable product cards.'), 'Homepage must preserve SSR sales links if inventory request fails');
assert.ok(catalog.includes('class="catalog-whatsapp-contact"') && catalog.includes(waNumber), 'Catalog must offer direct WhatsApp buying');
assert.ok(read('dropzone/index.html').includes('Chat on WhatsApp before payment') && read('dropzone/index.html').includes(waNumber), 'Speed Drift must offer WhatsApp before payment steps');
for (const hub of hubs) {
  const page = read('shop/' + hub.slug + '/index.html');
  assert.ok(page.includes('class="cta wa-shop-cta" href="' + waNumber), 'Missing direct WhatsApp button on ' + hub.slug);
  assert.ok(page.includes('href="/catalog?category=' + encodeURIComponent(hub.category) + '"'), 'Keep original shop browsing link on ' + hub.slug);
}
// Homepage links to real, crawlable collection sections rather than inventing
// a separate keyword landing page for every variant.
const collectionPaths = [
  ['pubg-mobile-accounts','m416-glacier','Glacier M416 accounts'],
  ['pubg-mobile-accounts','x-suits','X-Suit collections'],
  ['pubg-mobile-accounts','conqueror','Conqueror accounts'],
  ['pubg-mobile-accounts','mummy','Mummy outfits'],
  ['pubg-mobile-car-cards','bentley-bentayga','Bentley Bentayga cards'],
  ['pubg-mobile-car-cards','bentley-continental','Continental GTC cards'],
  ['pubg-mobile-car-cards','bentley-flying-spur','Flying Spur cards'],
  ['pubg-mobile-in-game-items','karambit-cards','Karambit skin cards'],
  ['pubg-mobile-in-game-items','sixtino-seventino','Sixtino Seventino cards'],
  ['pubg-mobile-in-game-items','taurino-assassino','Taurino Assassino items'],
];
const manifestLinks = new Set(JSON.parse(read('assets/catalog-index.json')).map(p=>p.url));
const accountSubhubs = {
  'm416-glacier': '/shop/pubg-mobile-accounts/m416-glacier/',
  'x-suits': '/shop/pubg-mobile-accounts/x-suits/',
  'conqueror': '/shop/pubg-mobile-accounts/conqueror/',
  'mummy': '/shop/pubg-mobile-accounts/mummy/',
};
for (const [slug,anchor,label] of collectionPaths) {
  const dest = accountSubhubs[anchor] || ('/shop/'+slug+'/#'+anchor);
  assert.ok(home.includes('href="'+dest+'">'+label+'</a>'),
    'Missing homepage high-intent inventory path: '+anchor);
  const page=read((accountSubhubs[anchor] || ('/shop/'+slug+'/')).replace(/^\//,'')+'index.html');
  if (accountSubhubs[anchor]) {
    assert.ok(page.includes('<h1>'), 'Missing collection sub-hub: '+anchor);
    continue;
  }
  const hubPage=read('shop/'+slug+'/index.html');
  const start=hubPage.indexOf('class="dr-feature-card" id="'+anchor+'"');
  assert.ok(start>0,'Missing collection content: '+anchor);
  const section=hubPage.slice(start,hubPage.indexOf('</section>',start));
  const destinations=[...section.matchAll(/<a class="product-card dr-feature-product" href="([^"]+)"/g)].map(m=>m[1]);
  assert.equal((section.match(/class="prod-img-wrap"/g)||[]).length,destinations.length,'Feature samples need actual visual product cards');
  assert.ok(!section.includes('<li><a href="/p/'), 'No plain text product links in collectible previews');
  assert.ok(section.includes('class="dr-feature-browse"'), 'Collection browsing link missing');
  assert.equal((section.match(/class="category-thumb prod-img"/g)||[]).length,destinations.length,'Every named preview needs its existing product image');
  assert.ok(destinations.length>0 && destinations.length<=4,
    'Feature section needs real product listings: '+anchor);
  for(const url of destinations)assert.ok(manifestLinks.has(url),'Feature points at non-product URL: '+url);
}
assert.ok(read('shop/pubg-mobile-car-cards/index.html').includes('<title>PUBG Mobile Car Skins for Sale: Bentley &amp; Ferrari | Digital Racer</title>'),
  'Car card SEO title must match real buying intent without altering product titles');
assert.ok(home.includes('href="/shop/pubg-mobile-uc-top-ups/">PUBG Mobile UC top-ups</a>'),
  'High-intent UC shoppers must reach canonical UC category');
for(const hub of hubs){
  const page=read('shop/'+hub.slug+'/index.html');
  for(const other of hubs.filter(x=>x.slug!==hub.slug)){
    assert.ok(page.includes('href="/shop/'+other.slug+'/">'+other.title.replace(/&/g,'&amp;')+'</a>'),
      'Other category links should lead to indexable, canonical shop hubs');
  }
}
// Buyers can enquire directly from every homepage product preview, not only the floating button.
const homeProductPreviews=[...home.matchAll(/<div class="dr-product-tile"><a href="\/p\//g)];
const homeProductWhatsApp=[...home.matchAll(/class="dr-card-whatsapp" href="https:\/\/wa\.me\/923454342911\?text=/g)];
assert.equal(homeProductPreviews.length,homeProductWhatsApp.length,'Homepage preview needs one WhatsApp purchase route per product');
assert.ok(homeProductPreviews.length >= 20,'Keep all original homepage product previews accessible');
console.log('Passed: 6 category links, crawlable landing pages and direct WhatsApp sales CTAs.');
assert.ok(read('shop/pubg-mobile-accounts/index.html').includes('<title>PUBG Mobile Accounts for Sale | Digital Racer</title>'), 'General account title must keep distinct buying intent');
assert.ok(read('shop/pubg-mobile-accounts/x-suits/index.html').includes('<title>PUBG Mobile X-Suit Accounts for Sale: Pharaoh &amp; More | Digital Racer</title>'), 'X-Suit title must keep distinct named suit intent');
