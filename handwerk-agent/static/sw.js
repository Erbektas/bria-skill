self.addEventListener("push", event => {
  const {title, case_id} = event.data.json();
  event.waitUntil(self.registration.showNotification(title, {body: case_id ? `#${case_id}` : "", icon: "/static/icon-192.png", data: {case_id}}));
});
self.addEventListener("notificationclick", event => {
  event.notification.close();
  const id = event.notification.data.case_id;
  event.waitUntil((async () => {
    const url = "/panel" + (id ? "#" + id : "");
    const [open] = await self.clients.matchAll({type: "window"});
    if (!open) return self.clients.openWindow(url);
    // navigate() fails for pages this worker does not control yet.
    try { await open.focus(); await open.navigate(url); } catch { await self.clients.openWindow(url); }
  })());
});
