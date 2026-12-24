// Shared presentation for existing and future generated feature collections.
// Keep packed pages, product URLs, titles, prices and JSON-LD unchanged on disk.
function escapeHtml(value) {return String(value??"").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;")}

function validProductPath(path){return /^\/p\/[a-z0-9-]+\/$/.test(path)}

function safePhoto(path){return typeof path==="string"&&/^\/images\/[a-zA-Z0-9_./%\-]+$/.test(path)&&!path.includes("..")}

function featurePath(path){return /^\/shop\/pubg-mobile-(?:accounts\/(?:m416-glacier|x-suits|mummy|m416-fool|conqueror|sports-car|m762|pharaoh|ace|old-accounts)|car-cards\/ferrari)(?:\/page\/[1-9]\d*)?\/$/.test(path)}

function renderFeaturePage(html,feed) {
  if(!html.includes("SHOP:FEATURE-COLLECTION;")||html.includes('data-dr-static-feature-shopping="1"')||!Array.isArray(feed))return html;
  const photos=new Map(feed.filter(p=>p&&validProductPath(p.url)&&safePhoto(p.thumbnail)).map(p=>[p.url,p.thumbnail]));
  function card(path,title,price,originalPhoto){
    const photo=photos.get(path)||originalPhoto;
    const img=safePhoto(photo)?'<img class="category-thumb" src="'+escapeHtml(photo)+'" alt="" loading="lazy" decoding="async" width="480" height="360">':'<span class="dr-feature-no-photo">Image unavailable</span>';
    return '<a class="product-card collection-product" href="'+path+'">'+img+'<strong>'+title+'</strong><span class="dr-feature-price">'+price+'</span><span class="dr-recommendation-view">View</span></a>';
  }
  let count=0;
  let out=html.replace(/<a class="collection-product" href="(\/p\/[a-z0-9-]+\/)">([\s\S]*?)<strong>([\s\S]*?)<\/strong><span>([\s\S]*?)<\/span><\/a>/g,(_,path,oldPhoto,title,price)=>{count++;const match=oldPhoto.match(/<img src="([^"]+)"/);return card(path,title,price,match&&match[1]);});
  out=out.replace(/<h2>More matching accounts<\/h2><ul class="compact">([\s\S]*?)<\/ul>/g,(original,body)=>{
    let n=0; const content=body.replace(/<li><a class="collection-link" href="(\/p\/[a-z0-9-]+\/)">([\s\S]*?)<\/a><small>([\s\S]*?)<\/small><\/li>/g,(_,path,title,price)=>{n++;return card(path,title,price,"")});
    if(!n||/<li>|collection-link/.test(content))return original;
    count+=n;return '<h2>More matching accounts</h2><div class="cards">'+content+'</div>';
  });
  if(!count)return html;
  out=out.replace(/<nav class="pages" aria-label="Collection pages">([\s\S]*?)<\/nav>/g,(_,body)=>{
    const links=Array.from(body.matchAll(/<a href="([^"]+)"( aria-current="page")?>Page (\d+)<\/a>/g));
    if(links.length<7)return _;
    const current=links.findIndex(x=>x[2]); if(current<0)return _;
    const make=(i,label)=>'<a href="'+links[i][1]+'"'+(i===current?' aria-current="page"':'')+'>'+label+'</a>';
    const selected=new Set([0,links.length-1,current-1,current,current+1].filter(i=>i>=0&&i<links.length));
    const visible=[...selected].sort((a,b)=>a-b).map(i=>make(i,links[i][3])).join("");
    const hidden=links.map((x,i)=>selected.has(i)?"":make(i,x[3])).join("");
    return '<nav class="pages dr-feature-pager" aria-label="Collection pages">'+(current>0?make(current-1,"Previous"):"")+visible+(current<links.length-1?make(current+1,"Next"):"")+(hidden?'<details><summary>All other pages</summary><div>'+hidden+'</div></details>':'')+'</nav>';
  });
  out=out.replace('<main id="content">','<main id="content" class="dr-feature-shopping">');
  const search='<form class="dr-feature-search" action="/catalog" method="get" role="search"><input type="hidden" name="category" value="Account"><label for="dr-feature-search">Search all PUBG Mobile accounts</label><div><input id="dr-feature-search" name="search" type="search" placeholder="Weapon, skin or account..." required><button type="submit">Search</button></div></form>';
  out=out.replace(/(<h1>[\s\S]*?<\/h1>)/,"$1"+search);
  const css='<style>.dr-feature-shopping .cards{grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;align-items:stretch}.dr-feature-shopping .collection-product{height:auto;min-width:0;overflow:hidden;text-decoration:none}.dr-feature-shopping .collection-product strong{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:3;overflow:hidden;line-height:1.45;min-height:4.35em;text-transform:none}.dr-feature-shopping .collection-product .category-thumb,.dr-feature-no-photo{display:block;width:100%;aspect-ratio:4/3;object-fit:contain;height:auto;border-radius:8px}.dr-feature-no-photo{display:grid;place-items:center;background:var(--panel);font-size:.8rem;color:var(--muted)}.dr-feature-shopping .dr-integrated-card .dr-recommendation-view{display:none!important}.dr-feature-search{margin:12px 0 18px}.dr-feature-search label{display:block;font-weight:600;font-size:.85rem;margin-bottom:5px}.dr-feature-search div{display:flex;gap:8px;max-width:560px}.dr-feature-search input,.dr-feature-search button{min-height:44px;border:1px solid var(--line);border-radius:7px;padding:8px;color:var(--text);background:var(--panel);font:inherit}.dr-feature-search input{flex:1;min-width:0;font-size:16px}.dr-feature-search button{color:var(--gold);font-weight:700;cursor:pointer}.dr-feature-pager details{flex-basis:100%}.dr-feature-pager summary{cursor:pointer;padding:8px;min-height:44px}.dr-feature-pager details div{display:flex;flex-wrap:wrap;gap:6px}@media(max-width:1000px){.dr-feature-shopping .cards{grid-template-columns:repeat(3,minmax(0,1fr))}}@media(max-width:700px){.dr-feature-shopping .cards{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}}@media(max-width:350px){.dr-feature-shopping .cards{grid-template-columns:minmax(0,1fr)}}</style>';
  return out.replace("</head>",css+"</head>");
}

async function serveFeatureCollection(request,assets,serveBundle){
  const url=new URL(request.url);
  if(!featurePath(url.pathname)||!["GET","HEAD"].includes(request.method))return null;
  const headers=new Headers(request.headers);
  for(const name of ["If-None-Match","If-Modified-Since","Range","If-Range"])headers.delete(name);
  const clean=new Request(request.url,{method:"GET",headers});
  const original=(await serveBundle(clean,assets))??await assets.fetch(clean);
  if(!original.ok||!(original.headers.get("Content-Type")||"").includes("text/html"))return original;
  try{
    const html=await original.clone().text();
    if(!html.includes("SHOP:FEATURE-COLLECTION;")||html.includes('data-dr-static-feature-shopping="1"')) {
      return request.method==="HEAD" ? new Response(null,{status:original.status,headers:original.headers}) : original;
    }
    const response=await assets.fetch(new Request(new URL("/assets/catalog-index.json",url.origin)));
    if(!response.ok)return original;
    const feed=await response.json();
    const transformed=renderFeaturePage(html,feed);
    if(transformed===html)return original;
    const resultHeaders=new Headers(original.headers);
    for(const name of ["Content-Length","Content-Encoding","ETag","Last-Modified","Content-Range","Accept-Ranges"])resultHeaders.delete(name);
    resultHeaders.set("Cache-Control","public, max-age=300");
    return new Response(request.method==="HEAD"?null:transformed,{status:original.status,headers:resultHeaders});
  }catch{return original}
}

export { featurePath, renderFeaturePage, serveFeatureCollection };
