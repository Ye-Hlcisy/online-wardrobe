const CACHE_NAME = "wardrobe-v1";
const assets = [
  "/",
  "/static/main.css",
  "/static/main.js",
  "/static/manifest.json"
];

self.addEventListener("install", evt=>{
    evt.waitUntil(caches.open(CACHE_NAME).then(c=>c.addAll(assets)))
})
self.addEventListener("fetch", evt=>{
    evt.respondWith(fetch(evt.request).catch(()=>caches.match(evt.request)))
})