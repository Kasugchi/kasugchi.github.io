const CACHE = 'estanteria-v24';
const SHELL = ['./', './index.html', './config.js', './manifest.webmanifest', './icon-192.png', './icon-512.png', './lib/three.min.js', './lib/OrbitControls.js'];
self.addEventListener('install', e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL))); self.skipWaiting(); });
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))));
  self.clients.claim();
});
/* La página y config.js (el enlace del Excel) se piden siempre a la red, saltándose la caché del navegador,
   para que un cambio de enlace llegue a todos al momento; sin conexión se usa la copia guardada.
   Las librerías (pesadas y que no cambian) salen de la copia y se actualizan por detrás.
   Las peticiones a Google no pasan por aquí: los datos de la hoja se guardan aparte en la página. */
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  const siempreNueva = e.request.mode === 'navigate' || u.pathname.endsWith('/config.js') || u.pathname.endsWith('/index.html');
  e.respondWith(caches.open(CACHE).then(async c => {
    const opts = {ignoreSearch: e.request.mode === 'navigate'};
    if (siempreNueva) {
      try {
        const r = await fetch(e.request, {cache: 'no-cache'});
        if (r.ok) c.put(e.request, r.clone());
        return r;
      } catch (err) {
        return (await c.match(e.request, opts)) || (await c.match('./index.html')) || Response.error();
      }
    }
    const guardada = await c.match(e.request, opts);
    const red = fetch(e.request).then(r => { if (r.ok) c.put(e.request, r.clone()); return r; }).catch(() => null);
    if (guardada) { e.waitUntil(red); return guardada; }
    return (await red) || Response.error();
  }));
});
