// =============================
// FIREBASE SERVICE WORKER (FCM)
// 100% WORKING VERSION
// =============================

// Use COMPAT VERSION for service worker (required)
importScripts("https://www.gstatic.com/firebasejs/10.7.0/firebase-app-compat.js");
importScripts("https://www.gstatic.com/firebasejs/10.7.0/firebase-messaging-compat.js");

// Firebase config (same as your site)
firebase.initializeApp({
  apiKey: "AIzaSyCe2P2F6k9xvy2t71DtCGUxaoC3gxzeKHs",
  authDomain: "unipick-97be6.firebaseapp.com",
  projectId: "unipick-97be6",
  messagingSenderId: "885476484930",
  appId: "1:885476484930:web:fc8c99efeec6e78a85cadb"
});

// Initialize messaging
const messaging = firebase.messaging();

// =============================
// BACKGROUND NOTIFICATIONS
// =============================
messaging.onBackgroundMessage((payload) => {
  console.log("Background message received:", payload);

  const title =
    payload.notification?.title ||
    payload.data?.title ||
    "UniPick";

  const options = {
    body:
      payload.notification?.body ||
      payload.data?.body ||
      "",
    icon: payload.notification?.icon || "/static/icons/notification.png",
    data: payload.data || {}   // IMPORTANT for click actions
  };

  self.registration.showNotification(title, options);
});

// =============================
// NOTIFICATION CLICK HANDLER
// =============================
self.addEventListener("notificationclick", (event) => {
  event.notification.close();

  const url = event.notification.data?.url || "/";

  event.waitUntil(
    clients.matchAll({ type: "window", includeUncontrolled: true }).then((clientList) => {
      // If a tab is already open → focus it
      for (const client of clientList) {
        if (client.url === url && "focus" in client) {
          return client.focus();
        }
      }
      // Otherwise → open a new tab
      if (clients.openWindow) {
        return clients.openWindow(url);
      }
    })
  );
});
