/* Network first, so every change you push shows up on the next open; the saved copy is only used offline. */
var C = 'bg-v2';
self.addEventListener('install', function (e) { self.skipWaiting(); });
self.addEventListener('activate', function (e) { e.waitUntil(self.clients.claim()); });
self.addEventListener('fetch', function (e) {
  var r = e.request;
  if (r.method !== 'GET') return;
  /* Firebase's own scripts (a fixed version, so a saved copy is always right): kept, so a slow network can't leave the
     app without them. */
  if (/^https:\/\/www\.gstatic\.com\/firebasejs\//.test(r.url)) {
    e.respondWith(caches.match(r).then(function (hit) {
      return hit || fetch(r).then(function (res) { if (res.ok || res.type === 'opaque') { var copy = res.clone(); caches.open(C).then(function (c) { c.put(r, copy); }); } return res; });
    }));
    return;
  }
  if (new URL(r.url).origin !== location.origin) return;
  /* The Computer's engine files (engine/v/) are named after their contents, so a saved copy is always right: kept for
     good, never fetched again. */
  if (/\/engine\/v\//.test(r.url)) {
    e.respondWith(caches.match(r).then(function (hit) {
      return hit || fetch(r).then(function (res) { if (res.ok) { var copy = res.clone(); caches.open(C).then(function (c) { c.put(r, copy); }); } return res; });
    }));
    return;
  }
  e.respondWith(fetch(r, { cache: 'no-cache' }).then(function (res) {
    var copy = res.clone(); caches.open(C).then(function (c) { c.put(r, copy); }); return res;
  }).catch(function () { return caches.match(r); }));
});
