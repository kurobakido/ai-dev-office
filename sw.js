// 폰에 설치(홈 화면에 추가)할 수 있게 해주는 서비스 워커
// - 앱 화면 파일만 저장해 둠. Claude API 요청·API 키는 절대 저장하지 않음
// - 항상 인터넷의 최신 버전을 먼저 쓰고, 인터넷이 없을 때만 저장본을 씀
const CACHE = "ai-dev-office-v1";
const SHELL = ["./", "./index.html", "./manifest.webmanifest", "./icons/icon-192.png", "./icons/icon-512.png"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin) return;   // API·CDN 요청은 건드리지 않음
  e.respondWith(
    fetch(e.request)
      .then(res => { const copy = res.clone(); caches.open(CACHE).then(c => c.put(e.request, copy)); return res; })
      .catch(() => caches.match(e.request))
  );
});
