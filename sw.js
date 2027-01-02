/* Formkurve service worker: keeps the app usable offline. Bump VERSION after changing files. */
const VERSION = 'formkurve-v1.15.0';
const ASSETS = ['./', './index.html', './manifest.webmanifest', './icon-192.png', './icon-512.png', './icon-maskable-512.png', './apple-touch-icon.png',
  './video/klimmzuege-1.webp', './video/kh_curls-1.webp', './video/hammercurls-1.webp', './video/kh_rudern-2.webp', './video/latziehen-1.webp',
  './video/pushdown-1.webp', './video/seitheben_maschine-1.webp', './video/butterfly-1.webp', './video/schulter_maschine-1.webp',
  './video/brustpresse-1.webp', './video/schraeg_presse-1.webp', './video/seitheben-1.webp', './video/bank_kh-1.webp',
  './video/bankdruecken-1.webp', './video/kh_schulter-1.webp', './video/liegestuetz-1.webp', './video/kniebeuge-1.webp'];
self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(ASSETS.map(u => new Request(u, { cache: 'reload' })))).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k.startsWith('formkurve-') && k !== VERSION).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== self.location.origin) return;
  if (new URL(req.url).pathname.endsWith('.mp4')) return; // Übungsvideos speichert die App selbst (07_video.js, Speicher 'fk-video')
  const nav = req.mode === 'navigate';
  e.respondWith((async () => {
    const cache = await caches.open(VERSION);
    const key = nav ? './index.html' : req;
    const cached = await cache.match(key, { ignoreSearch: true });
    const fresh = fetch(req).then(res => {
      if (res && res.ok && res.type === 'basic') cache.put(key, res.clone());
      return res;
    }).catch(() => null);
    if (cached) { e.waitUntil(fresh); return cached; }
    const res = await fresh;
    if (res) return res;
    return (nav && await cache.match('./')) || new Response('Offline', { status: 503, headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
  })());
});
