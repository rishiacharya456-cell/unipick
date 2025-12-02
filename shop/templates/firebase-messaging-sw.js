// static/firebase-messaging-sw.js (client-side sw)
importScripts('https://www.gstatic.com/firebasejs/10.7.0/firebase-app.js');
importScripts('https://www.gstatic.com/firebasejs/10.7.0/firebase-messaging.js');

firebase.initializeApp({
  apiKey: "AIzaSyCe2P2F6k9xvy2t71DtCGUxaoC3gxzeKHs",
  authDomain: "unipick-97be6.firebaseapp.com",
  projectId: "unipick-97be6",
  messagingSenderId: "885476484930",
  appId: "1:885476484930:web:fc8c99efeec6e78a85cadb"
});

const messaging = firebase.messaging();

messaging.onBackgroundMessage(function(payload) {
  const title = payload.notification?.title || payload.data?.title || 'UniPick';
  const options = {
    body: payload.notification?.body || payload.data?.body || '',
    icon: payload.notification?.icon || '/static/icons/notification.png',
    data: payload.data || {}
  };
  self.registration.showNotification(title, options);
});

self.addEventListener('notificationclick', function(event) {
  event.notification.close();
  const url = event.notification.data?.url || '/';
  event.waitUntil(clients.openWindow(url));
});
