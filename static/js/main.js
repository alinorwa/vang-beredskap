// static/js/main.js

// إخبار HTMX باستخدام رمز الأمان الخاص بـ Django في كل الطلبات
document.body.addEventListener('htmx:configRequest', (event) => {
    // محاولة جلب الرمز من ملفات الكوكيز
    const csrfToken = document.cookie.split('; ').find(row => row.startsWith('csrftoken='))?.split('=')[1];
    if (csrfToken) {
        event.detail.headers['X-CSRFToken'] = csrfToken;
    }
});