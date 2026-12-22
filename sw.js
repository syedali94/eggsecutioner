// Eggsecutioner service worker — network-first for code, cache-first for heavy assets.
// Version bump invalidates everything so deploys reach players immediately.
const CACHE = 'eggsec-v115'; // MUST match GAME_VERSION in game.js — bump both together
const CORE = ['./', './index.html', './style.css', './game.js', './cloud.js', './manifest.json'];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(CORE)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.origin !== location.origin) return;
  const isAsset = /\.(png|jpg|jpeg|mp4|woff2)$/.test(url.pathname);
  if (isAsset) {
    // heavy media: cache-first (they are versioned by the SW cache version)
    e.respondWith(
      caches.match(e.request).then((hit) => hit || fetch(e.request).then((res) => {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put(e.request, copy));
        return res;
      }).catch(() => hit))
    );
  } else {
    // html/js/css: network-first so updates ship instantly, cache as offline fallback
    e.respondWith(
      fetch(e.request).then((res) => {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put(e.request, copy));
        return res;
      }).catch(() => caches.match(e.request))
    );
  }
});
