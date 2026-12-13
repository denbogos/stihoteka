/* Service Worker «Стихотека» — shell precache + stale-while-revalidate */
const SHELL_CACHE = "stihoteka-shell-5655fff849";
const PAGES_CACHE = "stihoteka-pages-5655fff849";
const FAVORITES_CACHE = "stihoteka-favorites-v1";
const SHELL_URLS = [
  "/",
  "/search/",
  "/favorites/",
  "/assets/styles.css",
  "/assets/app.js",
  "/assets/trainer.js",
  "/assets/search.js",
  "/assets/icon.svg",
  "/assets/icon-192.png",
  "/manifest.webmanifest",
  "/search-index.json"
];
const HOME_URL = "/";
const FAVORITES_URL = "/favorites/";

const OFFLINE_HTML = "<!DOCTYPE html><html lang=\"ru\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><title>Нет сети — Стихотека</title><style>body{font-family:system-ui,sans-serif;background:#FAF6EE;color:#1F1A17;padding:2rem;max-width:540px;margin:0 auto;line-height:1.6}a{color:#7A1F2B;font-weight:600}.links{display:flex;flex-wrap:wrap;gap:1rem}</style></head><body><h1>Нет подключения к интернету</h1><p>Эта страница ещё не сохранена в локальном кэше. Вы можете открыть главную или ранее просмотренные стихи и раздел «Избранное».</p><p class=\"links\"><a href=\"/\">Перейти на главную</a><a href=\"/favorites/\">Открыть «Избранное»</a></p></body></html>";

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(SHELL_CACHE).then((cache) => cache.addAll(SHELL_URLS)).catch(() => undefined)
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  const keep = new Set([SHELL_CACHE, PAGES_CACHE, FAVORITES_CACHE]);
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => !keep.has(k)).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") {
    return;
  }
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) {
    return;
  }

  if (req.mode === "navigate") {
    const cacheKey = url.search ? url.origin + url.pathname : req;
    event.respondWith(
      caches.match(req, { ignoreSearch: true }).then((cached) => {
        const networkFetch = fetch(req)
          .then((res) => {
            if (res && res.ok) {
              const copy = res.clone();
              caches.open(PAGES_CACHE).then((cache) => cache.put(cacheKey, copy)).catch(() => undefined);
            }
            return res;
          })
          .catch(() => null);

        if (cached) {
          event.waitUntil(networkFetch);
          return cached;
        }
        return networkFetch.then((res) => {
          if (res) {
            return res;
          }
          return new Response(OFFLINE_HTML, {
            status: 503,
            headers: { "Content-Type": "text/html; charset=utf-8" },
          });
        });
      })
    );
    return;
  }

  event.respondWith(
    caches.match(req).then((cached) => {
      const networkFetch = fetch(req)
        .then((res) => {
          if (res && res.ok) {
            const copy = res.clone();
            return caches
              .open(SHELL_CACHE)
              .then((cache) => cache.put(req, copy))
              .catch(() => undefined)
              .then(() => res);
          }
          return res;
        })
        .catch(() => cached);
      if (cached) {
        event.waitUntil(networkFetch);
        return cached;
      }
      return networkFetch;
    })
  );
});
