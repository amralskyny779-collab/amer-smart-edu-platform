const CACHE_NAME = 'amer-smart-edu-shell-v16';
const APP_SHELL = [
  './',
  './index.html',
  './manifest.json',
  './assets/logo.svg',
  './assets/icon-192.png',
  './assets/icon-512.png',
  './assets/platform-crest.png',
  './vendor/qrcode.js',
  './css/design-system.css?v=16',
  './css/components.css?v=16',
  './data/seed-pack.js',
  './js/standalone-backend.js',
  './js/api.js',
  './js/offline-vault.js',
  './js/install-share.js',
  './js/views-public-auth.js',
  './js/views-primary-literacy.js',
  './js/views-student.js',
  './js/views-ministerial.js?v=16',
  './js/ministerial-extra-data.js?v=16',
  './js/views-study-tools.js?v=16',
  './js/views-settings.js?v=16',
  './js/views-ai.js',
  './js/views-teacher.js',
  './js/views-parent-live.js',
  './js/views-admin.js',
  './js/app.js'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(APP_SHELL)).catch(() => {})
  );
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.pathname.includes('/api/')) return;
  if (url.pathname.endsWith('.apk') || url.pathname.endsWith('.mp4')) return;
  event.respondWith(
    fetch(req).then((resp) => {
      if (resp && resp.status === 200) {
        const clone = resp.clone();
        caches.open(CACHE_NAME).then((cache) => cache.put(req, clone));
      }
      return resp;
    }).catch(() =>
      caches.match(req).then((cached) => cached || caches.match('./index.html'))
    )
  );
});
