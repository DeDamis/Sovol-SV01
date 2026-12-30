# Mainsail HTTPS sessions

The site uses the existing Moonraker account. Open `/signin` to sign in or `/signout` to close this browser session. The hostname and IP have separate cookies. Sign-out closes the session's sockets and discards its tokens without revoking other devices. It does not stop prints. Reload the page after expiry or a service restart.

The Tornado service forwards credentials to Moonraker over loopback. It stores tokens only in memory and issues an opaque, host-only Secure, HttpOnly, SameSite=Strict cookie. Sessions last 12 hours. The service refreshes the access token on demand and relays WebSockets so logout and expiry can close live connections. Keep Moonraker on loopback with mandatory login. The web service depends on the Tornado package in Moonraker's Python environment.

## Deployment notes

- Install `session.py` and `session.html` under `/opt/sv01-session` as root-owned, read-only to the service. In the systemd template replace both occurrences of `@ACCOUNT@` with the Pi account. Install as `sv01-session.service`, reload systemd and enable the unit. Nginx runs as www-data.
- Back up the current site first. Keep the existing TLS certificate, key, static root, HTTP redirect and local Moonraker upstream named `apiserver`. Define the following in the Nginx HTTP context.

  ```nginx
  limit_req_zone $binary_remote_addr zone=sv01_login:1m rate=10r/m;
  upstream sv01_sessions { server unix:/run/sv01-session/broker.sock; }
  ```

- Restrict the TLS virtual host to the certificate's actual names and addresses. Disable access logging of private URLs. Replace its locations and closing brace with [locations.conf](locations.conf). This replaces the offline service worker and disables unused webcam routes. Keep the internal check inaccessible from the network and preserve the form's same-origin referrer policy.
- Run `nginx -t` before reload. Verify anonymous dashboard requests redirect to the sign-in form, protected requests return 401 and the internal check returns 404. Verify a real sign-in from a trusted browser after upgrades. To roll back, restore the previous Nginx site, validate and reload it, then disable the session unit. Keep Moonraker login enforcement enabled.

## Isolated checks

Run `bash test.sh` as the Pi account with Nginx, OpenSSL and the Moonraker Python environment available. The test uses temporary loopback ports 18444 and 17891 and a dummy backend. It checks form origin handling, cookies, token forwarding, renewal, WebSockets and logout. The test hostname resolves to loopback inside the test process.
