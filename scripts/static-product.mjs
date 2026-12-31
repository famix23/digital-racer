// Apply at the existing Workers packaging step, before HTML is gzipped.
// Canonical pages already contain the listing, offer, photos and related links.
// Keep the legacy ?item= renderer and special-order flow as fallbacks.
export function useRenderedProduct(html) {
  const lookup = "const productUrlsReady = fetch('/p/index.json')";
  const renderer = 'if (!itemName) document.getElementById(\'prod-title\')';
  if (!html.includes('<script>window.DR_PRESET = ') || html.includes('const renderedPhotos =') ||
      !html.includes('id="main-display-img"') || !html.includes('id="buy-btn"') ||
      html.includes('id="prod-desc"><p><strong>Pre-launch enquiry:')) return html;
  // Fail open to the original renderer if the template contract changes.
  if (!html.includes(lookup) || !html.includes(renderer)) return html;
  return html.replace(lookup, `const renderedPhotos = preset && !urlParams.has('item')
    ? Array.from(document.querySelectorAll('#gallery-container img.gal-thumb'), image => image.getAttribute('src'))
    : [];
  if (preset && !urlParams.has('item') && !renderedPhotos.length) {
    const hero = document.getElementById('main-display-img');
    if (hero && hero.getAttribute('src')) renderedPhotos.push(hero.getAttribute('src'));
  }
  const productUrlsReady = renderedPhotos.length ? null : fetch('/p/index.json')`)
    .replace(renderer, `if (renderedPhotos.length) {
    window.galleryImages = renderedPhotos;
  } else ${renderer}`);
}


// Long URL slugs cease to be valid merchant SKUs after 50 characters.
// Omit that optional field instead of truncating or inventing identifiers.
// Preserve any genuine SKU that is independent of the URL.
export function omitLongSlugSku(html, url) {
  const slug = url.split("/")[2];
  if (!slug || slug.length <= 50 || !/^[a-z0-9-]+$/.test(slug)) return html;
  return html.replace(/<script type="application\/ld\+json">([^]*?)<\/script>/g, (script, body) => {
    const product = JSON.parse(body);
    if (product["@type"] !== "Product" || product.sku !== slug ||
        product.url !== "https://www.digitalracer.store" + url) return script;
    delete product.sku;
    return '<script type="application/ld+json">\n' +
      JSON.stringify(product, null, 1).replaceAll("</", "<\\/") + "\n</script>";
  });
}
