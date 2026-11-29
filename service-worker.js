// Offline shell + exactly one last successful briefing cache key.
const CACHE_VERSION = 'mk-static-v2';
const NEWS_CACHE = 'mk-news-v1';
const APP_FILES = [
  './', './index.html', './styles.css', './app.js',
  './manifest.webmanifest', './assets/icon-192.png', './assets/icon-512.png'
];
const BRIEFING_KEY = new URL('./data/briefing.json', self.registration.scope).toString();

self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE_VERSION).then(cache => cache.addAll(APP_FILES)));
  self.skipWaiting();
});

self.addEventListener('activate', event => {
  event.waitUntil(caches.keys().then(names => Promise.all(
    names.filter(name => name !== CACHE_VERSION && name !== NEWS_CACHE).map(name => caches.delete(name))
  )));
  self.clients.claim();
});

self.addEventListener('fetch', event => {
  const request = event.request;
  if (request.method !== 'GET') return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;

  if (url.pathname === new URL(BRIEFING_KEY).pathname) {
    event.respondWith((async () => {
      const store = await caches.open(NEWS_CACHE);
      try {
        const live = await fetch(request, {cache:'no-store'});
        if (!live.ok) throw new Error(`HTTP ${live.status}`);
        await store.put(BRIEFING_KEY, live.clone());
        return live;
      } catch {
        return (await store.match(BRIEFING_KEY)) || Response.error();
      }
    })());
    return;
  }

  event.respondWith(
    caches.match(request).then(hit => hit || fetch(request))
  );
});
