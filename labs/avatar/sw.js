/* Service Worker nur für das Avatar-Labor (Scope /Formkurve/labs/avatar/). Netz zuerst, bei Offline aus dem Cache.
   Unabhängig vom Service Worker der App; berührt weder deren Cache noch gespeicherte Trainingsdaten. */
const CACHE = 'avatar-lab-v1';
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== self.location.origin) return;
  e.respondWith(fetch(req).then(res => {
    if (res && res.ok && res.type === 'basic') { const c = res.clone(); caches.open(CACHE).then(cc => cc.put(req, c)); }
    return res;
  }).catch(() => caches.match(req, { ignoreSearch: false }).then(r => r || caches.match(req, { ignoreSearch: true })).then(r => r || new Response('Offline', { status: 503 }))));
});
