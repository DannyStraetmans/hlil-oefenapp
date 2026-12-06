/* HL-ILS Oefen-app service worker: offline app shell + Android share target. */
const CACHE = 'hlil-oefen-v2';
const SHELL = ['./', './index.html', './manifest.webmanifest', './icons/icon.svg', './icons/icon-192.png', './icons/icon-512.png', './icons/icon-180.png'];

self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});

function inbox(files) {
  return new Promise((resolve, reject) => {
    const open = indexedDB.open('hlil-oefen', 1);
    open.onupgradeneeded = () => {
      const d = open.result;
      d.createObjectStore('songs', {keyPath: 'id'});
      d.createObjectStore('files');
      d.createObjectStore('inbox', {autoIncrement: true});
      d.createObjectStore('settings');
    };
    open.onerror = () => reject(open.error);
    open.onsuccess = () => {
      const tx = open.result.transaction('inbox', 'readwrite');
      for (const f of files) tx.objectStore('inbox').add({name: f.name, blob: f});
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error);
    };
  });
}

self.addEventListener('fetch', event => {
  const url = new URL(event.request.url);
  if (event.request.method === 'POST' && url.pathname.endsWith('/share-target')) {
    event.respondWith((async () => {
      const form = await event.request.formData();
      const files = form.getAll('song').filter(f => f && typeof f === 'object');
      if (files.length) await inbox(files);
      return Response.redirect('./?shared=1', 303);
    })());
    return;
  }
  if (event.request.method !== 'GET' || url.origin !== location.origin) return;
  // App shell: network first (fresh updates), cache as offline fallback.
  event.respondWith(fetch(event.request).then(response => {
    const copy = response.clone();
    caches.open(CACHE).then(cache => cache.put(event.request, copy));
    return response;
  }).catch(() => caches.match(event.request, {ignoreSearch: true}).then(r => r || caches.match('./index.html'))));
});
