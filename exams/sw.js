const C='afq-exams-v100';
const CORE=['./','index.html','supabase.js','manifest.webmanifest','icon-192.png','img/hero.webp','img/class-hamdan.jpg','data/curriculum96.json','img/map.webp','img/boyPortrait.webp','img/girlPortrait.webp'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(C).then(c=>c.addAll(CORE.map(x=>new Request(x,{cache:'reload'})))).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==C).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{
  const u=new URL(e.request.url);
  if(e.request.method!=='GET'||u.origin!==location.origin||u.pathname.endsWith('k.bin'))return;
  if(u.pathname.startsWith('/ufuq-scene-audio/')&&!e.request.headers.has('Range')){
    e.respondWith((async()=>{
      const cache=await caches.open(C),cached=await cache.match(e.request);
      if(cached)return cached;
      const response=await fetch(e.request);
      if(response.status===200&&/^(audio\/|application\/json)/i.test(response.headers.get('content-type')||'')){
        try{await cache.put(e.request,response.clone())}catch{}
      }
      return response
    })());return
  }
  if(u.pathname.startsWith('/exams/media/voice/')){
    e.respondWith(fetch('/ufuq-scenes/voice/'+u.pathname.split('/').pop()));return
  }
  if(e.request.headers.has('Range'))return;
  const nav=e.request.mode==='navigate'||u.pathname.endsWith('.html')||u.pathname.endsWith('/')||u.pathname.endsWith('.json');
  e.respondWith(fetch(e.request,nav?{cache:'no-store'}:{}).then(r=>{if(r.ok){const cp=r.clone();caches.open(C).then(c=>c.put(e.request.url.split('?')[0],cp))}return r})
   .catch(()=>caches.match(e.request.url.split('?')[0]).then(r=>r||caches.match('index.html'))));
});
