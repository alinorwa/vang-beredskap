const CACHE_NAME = 'vang-beredskap-v1';
const OFFLINE_URL = '/offline/';

// 1. عند تثبيت التطبيق لأول مرة: نحفظ صفحة الأوفلاين في ذاكرة الهاتف/الكمبيوتر
self.addEventListener('install', (event) => {
    event.waitUntil(
        caches.open(CACHE_NAME).then((cache) => {
            return cache.addAll([
                OFFLINE_URL,
                'https://cdn.tailwindcss.com' // حفظ مكتبة التصميم لتعمل بدون إنترنت
            ]);
        })
    );
    self.skipWaiting();
});

// 2. اعتراض الطلبات: إذا انقطع الإنترنت (Telenor nede)، نعرض شاشة الطوارئ
self.addEventListener('fetch', (event) => {
    // نتأكد أن الطلب هو طلب انتقال لصفحة (Navigation)
    if (event.request.mode === 'navigate') {
        event.respondWith(
            fetch(event.request).catch(() => {
                // إذا فشل الاتصال بالإنترنت، جلب صفحة الأوفلاين من الذاكرة (Cache)
                return caches.match(OFFLINE_URL);
            })
        );
    }
});