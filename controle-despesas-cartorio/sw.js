// Guarda o app no aparelho para abrir mesmo sem internet.
var VERSAO = "despesas-cartorio-v3";
var ARQUIVOS = ["./", "./index.html", "./estilo.css", "./manifest.webmanifest", "./icones/icone-192.png", "./icones/icone-512.png", "./icones/icone-180.png"];

self.addEventListener("install", function (e) {
  e.waitUntil(caches.open(VERSAO).then(function (c) { return c.addAll(ARQUIVOS); }).then(function () { return self.skipWaiting(); }));
});
self.addEventListener("activate", function (e) {
  e.waitUntil(caches.keys().then(function (ks) {
    return Promise.all(ks.filter(function (k) { return k !== VERSAO; }).map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});
// Rede primeiro (pega atualizações); sem internet, usa a cópia guardada.
self.addEventListener("fetch", function (e) {
  if (e.request.method !== "GET" || new URL(e.request.url).origin !== self.location.origin) return;
  e.respondWith(fetch(e.request).then(function (r) {
    var copia = r.clone(); caches.open(VERSAO).then(function (c) { c.put(e.request, copia); }); return r;
  }).catch(function () {
    return caches.match(e.request, { ignoreSearch: true }).then(function (r) { return r || caches.match("./index.html"); });
  }));
});
