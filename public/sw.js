// Offline cache: app shell + libraries. Bump VERSION on each release.
const VERSION = "ricaci-v8";
const SHELL = ["./", "./index.html", "./manifest.webmanifest", "./icon-192.png", "./geo.json",
  "https://cdnjs.cloudflare.com/ajax/libs/pdfmake/0.2.10/pdfmake.min.js",
  "https://cdnjs.cloudflare.com/ajax/libs/pdfmake/0.2.10/vfs_fonts.js",
  "https://cdn.jsdelivr.net/npm/exifr@7.1.3/dist/lite.umd.js"];
// pdf.js is loaded only when a report PDF is added, so it is cached on first use (cache-first below).
self.addEventListener("install", e => e.waitUntil(caches.open(VERSION).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())));
self.addEventListener("activate", e => e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== VERSION).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener("fetch", e => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.hostname === "nominatim.openstreetmap.org" || url.pathname.startsWith("/api/")) return;
  // network first for the page, cache first for libraries
  if (e.request.mode === "navigate") {
    e.respondWith(fetch(e.request).then(r => { const copy = r.clone(); caches.open(VERSION).then(c => c.put("./index.html", copy)); return r; }).catch(() => caches.match("./index.html")));
  } else {
    e.respondWith(caches.match(e.request).then(hit => hit || fetch(e.request).then(r => { if (r.ok && url.hostname.includes("cdn")) { const copy = r.clone(); caches.open(VERSION).then(c => c.put(e.request, copy)); } return r; })));
  }
});
