/* Pai Handy as a phone app. Nothing is kept on the phone: printer data and pictures always come from the PC.
   When the PC cannot be reached, opening the app shows a short message in place of a browser error. */
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  if (e.request.mode !== 'navigate') return;
  e.respondWith(fetch(e.request).catch(() => new Response(
    '<!DOCTYPE html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Pai Handy</title>' +
    '<body style="font:17px system-ui;margin:0;min-height:100vh;display:grid;place-items:center;background:#262e30;color:#fff;text-align:center">' +
    '<div style="padding:24px"><h1 style="font-size:22px">Cannot reach the printer PC</h1><p>Check your connection, then try again.</p>' +
    '<p><a href="/" style="color:#35d06f">Try again</a></p></div>', {headers: {'Content-Type': 'text/html; charset=utf-8'}})));
});
