"""Local session broker for Mainsail. Only Nginx can reach its Unix socket."""
import asyncio
import json
import logging
import secrets
import sys
import time
from pathlib import Path

from tornado import httpclient, httpserver, ioloop, netutil, template, web, websocket

API = "http://127.0.0.1:7125"
WS = "ws://127.0.0.1:7125/websocket"
COOKIE = "__Host-sv01"
LIFETIME = 12 * 3600
PAGE = Path(__file__).with_name("session.html").read_text(encoding="utf-8")
sessions = {}


async def post(path, body):
    response = await httpclient.AsyncHTTPClient().fetch(
        API + path, method="POST", body=json.dumps(body),
        headers={"Content-Type": "application/json"},
        follow_redirects=False, request_timeout=8,
    )
    return json.loads(response.body)["result"]


class Session:
    def __init__(self, result):
        self.token = result["token"]
        self.refresh = result["refresh_token"]
        self.renew = time.monotonic() + 3000
        self.end = time.monotonic() + LIFETIME
        self.lock = asyncio.Lock()
        self.sockets = set()

    async def authorization(self):
        async with self.lock:
            if time.monotonic() >= self.renew:
                result = await post("/access/refresh_jwt", {"refresh_token": self.refresh})
                self.token = result["token"]
                self.renew = time.monotonic() + 3000
            return "Bearer " + self.token


def invalidate(key):
    session = sessions.pop(key, None)
    if session:
        for ws in list(session.sockets):
            ws.disconnect()


def expire():
    for key, session in list(sessions.items()):
        if time.monotonic() >= session.end:
            invalidate(key)


async def current(handler):
    key = handler.get_cookie(COOKIE, "")
    session = sessions.get(key)
    if not session or time.monotonic() >= session.end:
        invalidate(key)
        raise web.HTTPError(401)
    try:
        authorization = await session.authorization()
    except httpclient.HTTPClientError as exc:
        if exc.code in (400, 401, 403):
            invalidate(key)
            raise web.HTTPError(401) from None
        raise web.HTTPError(503) from None
    if sessions.get(key) is not session:
        raise web.HTTPError(401)
    return session, authorization


class Check(web.RequestHandler):
    async def get(self):
        _, auth = await current(self)
        self.set_header("X-Session-Authorization", auth)
        self.set_status(204)


class Form(web.RequestHandler):
    def set_default_headers(self):
        self.set_header("Cache-Control", "no-store")
        self.set_header("Content-Security-Policy",
                        "default-src 'none'; style-src 'unsafe-inline'; "
                        "form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.set_header("Referrer-Policy", "same-origin")

    def get(self, action, error=""):
        self.finish(template.Template(PAGE, autoescape="xhtml_escape").generate(
            logout=action == "signout", error=error))

    async def post(self, action):
        if self.request.headers.get("Origin") != "https://" + self.request.host:
            raise web.HTTPError(403)
        if action == "signout":
            invalidate(self.get_cookie(COOKIE, ""))
            self.clear_cookie(COOKIE, path="/", secure=True, httponly=True, samesite="Strict")
            self.redirect("/signin", status=303)
            return
        expire()
        if len(sessions) >= 64:
            raise web.HTTPError(503)
        try:
            result = await post("/access/login", {
                "username": self.get_body_argument("username"),
                "password": self.get_body_argument("password", strip=False),
                "source": "moonraker",
            })
        except httpclient.HTTPClientError as exc:
            if exc.code in (400, 401, 403):
                self.set_status(401)
                self.get(action, "Check your Moonraker username and password.")
                return
            raise web.HTTPError(503) from None
        invalidate(self.get_cookie(COOKIE, ""))
        key = secrets.token_urlsafe(32)
        sessions[key] = Session(result)
        self.set_cookie(COOKIE, key, secure=True, httponly=True, samesite="Strict",
                        path="/", max_age=LIFETIME)
        self.redirect("/", status=303)


class Bridge(websocket.WebSocketHandler):
    upstream = None
    session = None

    async def prepare(self):
        if self.request.headers.get("Origin") != "https://" + self.request.host:
            raise web.HTTPError(403)
        self.session, self.auth = await current(self)

    async def open(self):
        key = self.get_cookie(COOKIE, "")
        if sessions.get(key) is not self.session:
            self.close()
            return
        self.session.sockets.add(self)
        try:
            request = httpclient.HTTPRequest(
                WS,
                headers={"Authorization": self.auth}, connect_timeout=6)
            self.upstream = await websocket.websocket_connect(request)
            if not self.ws_connection or sessions.get(key) is not self.session:
                self.disconnect()
                return
            ioloop.IOLoop.current().spawn_callback(self.receive)
        except Exception:
            self.disconnect()

    async def receive(self):
        try:
            while self.upstream:
                msg = await self.upstream.read_message()
                if msg is None:
                    break
                await self.write_message(msg, binary=isinstance(msg, bytes))
        finally:
            self.disconnect()

    async def on_message(self, message):
        if self.upstream:
            await self.upstream.write_message(message, binary=isinstance(message, bytes))

    def disconnect(self):
        self.close()
        self.on_close()

    def on_close(self):
        if self.session:
            self.session.sockets.discard(self)
        if self.upstream:
            self.upstream.close()
            self.upstream = None


async def run(path):
    app = web.Application([
        (r"/(signin|signout)", Form),
        (r"/check", Check),
        (r"/websocket", Bridge),
    ], log_function=lambda handler: None, websocket_ping_interval=30)
    server = httpserver.HTTPServer(app, max_body_size=8192, xheaders=False)
    server.add_socket(netutil.bind_unix_socket(path, mode=0o660))
    ioloop.PeriodicCallback(expire, 10000).start()
    await asyncio.Event().wait()


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    asyncio.run(run(sys.argv[1]))
