# Error pages

Echo, the speech-bubble mascot, appears on every error page. It is drawn in code (`frontend/src/components/errors/Echo.tsx`), so it needs no image files and follows dark mode.

| Page | When it shows | Where it lives |
|---|---|---|
| 404 · Page not found | A signed-in user opens an address the app doesn't have | `NotFoundPage.tsx`, the catch-all route in `App.tsx` |
| Something went wrong | A page crashes while rendering, or a page's code fails to load after a deploy | `ErrorBoundary.tsx`, around each page and around the whole app |
| 503 · Back soon | An API call fails with 502, 503, 504 or no response, **and** `/api/health` also fails | `ServiceStatusOverlay.tsx` + `store/serviceStatusStore.ts` |
| No connection | The same, but the browser reports it is offline | Same as above |
| Maintenance | The whole site is unreachable (for example, the frontend container is restarting during a deploy) | `deploy/maintenance/maintenance.html`, served by the host nginx |

The in-app 503 and offline screens sit on top of the page instead of replacing it, so anything a learner has typed survives. They recheck `/api/health` every 10 seconds and when the browser comes back online, then refresh the data and disappear.

A single failing request never shows the 503 screen on its own: the health check must fail too. A slow upload that times out with a 504, while the server is otherwise fine, does not interrupt the learner.

## Installing the maintenance page on the server

The host nginx (where TLS ends) is outside this repository, so this is a one-time manual step.

1. Copy the page to the server:

   ```bash
   sudo mkdir -p /var/www/spoken-social-errors
   sudo cp deploy/maintenance/maintenance.html /var/www/spoken-social-errors/
   ```

2. In the host nginx `server { … }` block for `social.edupyramids.org`, add:

   ```nginx
   error_page 502 503 504 /maintenance.html;
   location = /maintenance.html {
       root /var/www/spoken-social-errors;
       internal;
   }
   ```

   Leave `proxy_intercept_errors` off. nginx still shows the page when it cannot reach the containers at all, but the backend's own error responses pass through to the app untouched.

3. Test and reload:

   ```bash
   sudo nginx -t
   sudo systemctl reload nginx
   ```

Copy the file again whenever `deploy/maintenance/maintenance.html` changes.
