// Tapaulicious service worker
const CACHE_NAME = "tapaulicious-v1";

// Pages and assets cached on first install
const PRECACHE_URLS = [
    "/",
    "/static/pwa/manifest.json",
    "/static/pwa/icons/icon-192.png",
    "/static/pwa/icons/icon-512.png",
];

self.addEventListener("install", (event) => {
    event.waitUntil(
        caches.open(CACHE_NAME).then((cache) => cache.addAll(PRECACHE_URLS))
    );
    self.skipWaiting();
});

self.addEventListener("activate", (event) => {
    event.waitUntil(
        caches.keys().then((keys) =>
            Promise.all(
                keys.filter((key) => key !== CACHE_NAME).map((key) => caches.delete(key))
            )
        )
    );
    self.clients.claim();
});

self.addEventListener("fetch", (event) => {
    const { request } = event;

    // Never cache non-GET requests (forms, cart, checkout, payments)
    if (request.method !== "GET") return;

    // Network-first for pages: fresh content when online, fallback to cache when offline
    if (request.mode === "navigate") {
        event.respondWith(
            fetch(request)
                .then((response) => {
                    const copy = response.clone();
                    caches.open(CACHE_NAME).then((cache) => cache.put(request, copy));
                    return response;
                })
                .catch(() => caches.match(request))
        );
        return;
    }

    // Cache-first for static assets (icons, css, images)
    if (request.destination === "image" || request.destination === "style" || request.destination === "font") {
        event.respondWith(
            caches.match(request).then(
                (cached) =>
                    cached ||
                    fetch(request).then((response) => {
                        const copy = response.clone();
                        caches.open(CACHE_NAME).then((cache) => cache.put(request, copy));
                        return response;
                    })
            )
        );
    }
});
