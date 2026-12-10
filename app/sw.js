/* HL-ILS Oefen-app service worker: offline app shell + Android share target.
   Bump VERSION with every release (also APP_VERSION in index.html). */
const VERSION = '1.3.0';
const CACHE = `hlil-oefen-${VERSION}`;
const SHELL = ['./', './index.html', './manifest.webmanifest', './icons/icon.svg', './icons/icon-192.png', './icons/icon-512.png', './icons/icon-180.png'];
const NETWORK_TIMEOUT_MS = 3500; // bad wifi in the rehearsal room: fall back to the cached app

self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE)
    .then(cache => cache.addAll(SHELL.map(u => new Request(u, {cache: 'reload'}))))
    .then(() => self.skipWaiting()));
});
self.addEventListener('activate', event => {
  event.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k.indexOf('hlil-oefen') === 0 && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

function inbox(files) {
  return new Promise((resolve, reject) => {
    const open = indexedDB.open('hlil-oefen', 1); // same version as the page
    open.onupgradeneeded = () => {
      const d = open.result;
      for (const [name, opts] of [['songs', {keyPath: 'id'}], ['files'], ['inbox', {autoIncrement: true}], ['settings']])
        if (!d.objectStoreNames.contains(name)) d.createObjectStore(name, opts);
    };
    open.onerror = () => reject(open.error);
    open.onsuccess = () => {
      const db = open.result, tx = db.transaction('inbox', 'readwrite');
      for (const f of files) tx.objectStore('inbox').add({name: f.name, blob: f});
      tx.oncomplete = () => { db.close(); resolve(); };
      tx.onabort = () => { db.close(); reject(tx.error); };
    };
  });
}

function scopeUrl(path) { return new URL(path, self.registration.scope).href; }

async function networkFirst(request) {
  const cache = await caches.open(CACHE);
  try {
    const response = await Promise.race([
      fetch(request.url, {cache: 'no-cache', credentials: 'same-origin'}),
      new Promise((_, reject) => setTimeout(() => reject(new Error('timeout')), NETWORK_TIMEOUT_MS)),
    ]);
    if (response && response.ok && response.type === 'basic') cache.put(scopeUrl('./index.html'), response.clone());
    return response;
  } catch (e) {
    return (await cache.match(scopeUrl('./index.html'))) || (await cache.match(scopeUrl('./'))) || Response.error();
  }
}

async function cacheFirst(request) {
  const cache = await caches.open(CACHE);
  const hit = await cache.match(request, {ignoreSearch: true});
  if (hit) return hit;
  const response = await fetch(request);
  if (response && response.ok && response.type === 'basic') cache.put(request, response.clone());
  return response;
}

self.addEventListener('fetch', event => {
  const request = event.request, url = new URL(request.url);
  if (request.method === 'POST' && url.pathname.endsWith('/share-target')) {
    event.respondWith((async () => {
      try {
        const form = await request.formData();
        const files = form.getAll('song').filter(f => f && typeof f === 'object');
        if (files.length) await inbox(files);
      } catch (e) { /* the page shows the library anyway */ }
      return Response.redirect(scopeUrl('./?shared=1'), 303);
    })());
    return;
  }
  if (request.method !== 'GET' || url.origin !== self.location.origin) return;
  const isPage = request.mode === 'navigate' || /\/(index\.html)?$/.test(url.pathname) || url.pathname.endsWith('.html');
  if (isPage && url.pathname.endsWith('/HL-Oefenapp.html')) return; // single-file copy: browser default
  if (url.pathname.endsWith('/sw.js')) return;
  event.respondWith(isPage ? networkFirst(request) : cacheFirst(request));
});
