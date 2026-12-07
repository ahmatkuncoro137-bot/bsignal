/* B Signal service worker — hanya menyimpan file aplikasi (shell) untuk offline.
   Data harga, berita & kalender TIDAK pernah di-cache: selalu diambil live. */
const CACHE = "bsignal-shell-v2";
const SHELL = ["./", "./index.html", "./manifest.json", "./icons/icon-192.png", "./icons/icon-512.png", "./icons/icon-96.png", "./icons/logo-512.jpg", "./icons/icon-180.png",
  "./assets/hero.webp", "./assets/robot.webp", "./assets/trophy.webp", "./assets/wreath-crown.webp", "./assets/wreath.webp", "./assets/crown.webp",
  "./assets/ic-news.webp", "./assets/ic-signal.webp", "./assets/ic-compass.webp", "./assets/ic-bank.webp", "./assets/ic-mosque.webp", "./assets/ic-calendar.webp", "./assets/ic-robot.webp", "./assets/ic-calc.webp", "./assets/ic-star.webp",
  "./assets/th-gold.webp", "./assets/th-btc.webp", "./assets/th-fx.webp"];
self.addEventListener("install", e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())); });
self.addEventListener("activate", e => { e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener("fetch", e => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== self.location.origin) return; // data pasar: langsung ke jaringan
  e.respondWith(fetch(e.request).then(r => { const cp = r.clone(); caches.open(CACHE).then(c => c.put(e.request, cp)); return r; }).catch(() => caches.match(e.request).then(r => r || caches.match("./index.html"))));
});
self.addEventListener("notificationclick", e => {
  e.notification.close();
  const target = (e.notification.data && e.notification.data.url) || "./index.html";
  e.waitUntil(self.clients.matchAll({type: "window"}).then(cs => { for (const c of cs) { if ("focus" in c) { c.navigate(target).catch(()=>{}); return c.focus(); } } return self.clients.openWindow(target); }));
});
