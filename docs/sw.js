/* Keeps the app on the phone, so it opens and the Computer plays without a connection.
   The app's own files are network first, so every change you push shows up on the next open; the saved copy is used when
   there is no connection, or when the network hasn't answered in 4 seconds.
   Files that never change under their name (Firebase's scripts of one version, the fonts, the engine's files in
   engine/v/, named after their contents) are kept for good: saved copy first. */
var C = 'bg-v2', WAIT = 4000;
var FIXED = /^https:\/\/(www\.gstatic\.com\/firebasejs|fonts\.googleapis\.com|fonts\.gstatic\.com)\//;
function kept(r, o) { return caches.open(C).then(function (c) { return c.match(r, o); }); }
/* only a whole, right answer is kept (not an error page, nor a Wi-Fi sign-in page the request was sent on to) */
function keep(r, res) {
  if (res.status !== 200 || res.redirected) return Promise.resolve();
  var copy = res.clone(); return caches.open(C).then(function (c) { return c.put(r, copy); }).catch(function () {});
}
function getFixed(url) {
  return kept(url).then(function (hit) {
    return hit || fetch(url, FIXED.test(url) ? { mode: 'cors', credentials: 'omit' } : {}).then(function (res) { return keep(url, res).then(function () { return res; }); });
  });
}
self.addEventListener('install', function () { self.skipWaiting(); });
self.addEventListener('activate', function (e) { e.waitUntil(self.clients.claim()); });
self.addEventListener('fetch', function (e) {
  var r = e.request;
  if (r.method !== 'GET') return;
  if (FIXED.test(r.url)) { e.respondWith(getFixed(r.url)); return; }
  if (new URL(r.url).origin !== location.origin) return;
  if (/\/engine\/v\//.test(r.url)) { e.respondWith(getFixed(r.url)); return; }
  var live = fetch(r, { cache: 'no-cache' }).then(function (res) { e.waitUntil(keep(r, res)); return res; });
  e.waitUntil(live.catch(function () {}));
  e.respondWith(kept(r, { ignoreSearch: r.mode === 'navigate' }).then(function (hit) {
    if (!hit) return live;
    return Promise.race([
      live.then(function (res) { return res.status >= 500 ? hit : res; }, function () { return hit; }),
      new Promise(function (ok) { setTimeout(function () { ok(hit); }, WAIT); })
    ]);
  }));
});

/* Once the app is up it asks for everything a game against the Computer needs, played on this phone before or not
   (see SW in build_app.py): `keep` lists the page's files; the engine's are in its manifest, the fonts' in their style
   sheet. What is already here isn't fetched again; what fails is tried at the next open. */
self.addEventListener('message', function (e) { if (e.data && e.data.keep) e.waitUntil(keepAll(e.data.keep)); });
function each(list, f) { return list.reduce(function (p, x) { return p.then(function () { return f(x); }); }, Promise.resolve()); }
function keepAll(urls) {
  var quiet = function (f) { return function (x) { return f(x).catch(function () {}); }; };
  return each(urls, quiet(function (u) {
    return getFixed(u).then(function (res) {
      if (!/^https:\/\/fonts\.googleapis\.com\//.test(u)) return;
      return res.text().then(function (css) {
        return each((css.match(/https:\/\/fonts\.gstatic\.com\/[^)'"]+/g) || []).filter(function (x, i, a) { return a.indexOf(x) === i; }), quiet(getFixed));
      });
    });
  })).then(function () {
    /* the engine: its list is kept last, so a list on the phone always has all its files */
    return fetch('engine/manifest.json', { cache: 'no-cache' }).then(function (res) {
      if (res.status !== 200) throw res.status;
      return res.clone().json().then(function (m) {
        return each([m.module, m.wasm].concat(m.files.map(function (f) { return f.url; })), function (u) {
          return getFixed(new URL('engine/' + u, location.href).href).then(function (r) { if (r.status !== 200) throw r.status; });
        });
      }).then(function () { return getFixed('engine/engine.worker.mjs'); }).then(function () { return keep('engine/manifest.json', res); });
    });
  }).catch(function () {});
}
