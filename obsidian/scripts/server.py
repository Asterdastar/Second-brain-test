#!/usr/bin/env python3
"""server.py - shows secondbrain/mapa.html on the private website, after the password. Python 3.10+, nothing to install.

It listens only on this computer, http://127.0.0.1:8765; Cloudflare Tunnel brings the visitors there. setup.py --web lets it start
with Windows, without a window. A second one ends at once, because the port is taken.
It only reads: the page, and exactly the pictures that the page names. An address from the internet is only looked up in that list
and never becomes a path, so nothing else in the vault can be reached.
The password is made from "klic" in ~/.secondbrain.json, see password(); it is too long to guess.
"""
import gzip
import hashlib
import hmac
import json
import os
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote

sys.dont_write_bytecode = True
import brain  # noqa: E402

TYPES = {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif",
         ".webp": "image/webp", ".avif": "image/avif", ".bmp": "image/bmp"}
FRAME = """<!doctype html><html lang="cs"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Second brain</title><style>body{background:#16171a;color:#ddd;font:18px system-ui;display:grid;place-content:center;min-height:90vh;gap:12px;padding:0 16px}
input,button{font:inherit;padding:10px;border-radius:6px;border:1px solid #555;background:#222;color:#eee;box-sizing:border-box;width:100%%;margin-top:10px}</style>%s</html>"""
LOGIN = """<form method="post" action="/"><label>%s
<input type="password" name="heslo" autocomplete="current-password" autofocus required></label><button>Otevřít mapu</button></form>
<script>if (location.hash.length > 1) { document.forms[0].heslo.value = location.hash.slice(1); history.replaceState(null, "", "/"); document.forms[0].submit(); }</script>"""


def digest(text):
    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()


def password(key):
    return digest(f"heslo {key}")[:24]


def same(a, b):
    return hmac.compare_digest(digest(a), digest(b))


class Server(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"       # on Windows it would let two of them share the port
    loaded = (None, b"", frozenset())           # (time and size of mapa.html, gzip of it, paths of its pictures in the vault)

    def __init__(self, port, base):
        self.base = base                        # the folder secondbrain/
        super().__init__(("127.0.0.1", port), Handler)

    def page(self):
        file = self.base / "mapa.html"
        stamp = (file.stat().st_mtime_ns, file.stat().st_size)
        if self.loaded[0] != stamp:
            data = file.read_bytes()
            inside = json.loads(re.search(rb'id="vaultData">(.*?)</script>', data, re.S)[1])
            names = {unquote(url)[3:] for url in inside["obrazky"].values() if url.startswith("../")}
            self.loaded = stamp, gzip.compress(data), frozenset(
                n for n in names if Path(n).suffix.lower() in TYPES and not re.search(r"^/|[\\:]|(^|/)\.\.(/|$)", n))      # only in the vault
        return self.loaded

    def handle_error(self, request, client_address):
        pass                                    # a visitor who went away; without a window there is nowhere to write


class Handler(BaseHTTPRequestHandler):
    server_version, sys_version, timeout = "second-brain", "", 30

    def log_message(self, *args):
        pass

    def answer(self, status, data=b"", kind="text/html; charset=utf-8", **more):
        headers = {"Content-Type": kind, "Content-Length": len(data), "Cache-Control": "no-store, no-transform", "Referrer-Policy": "no-referrer",
                   "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "X-Robots-Tag": "noindex, nofollow"}
        self.send_response(status)
        for name, value in {**headers, **{name.replace("_", "-"): value for name, value in more.items()}}.items():
            self.send_header(name, str(value))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def say(self, status, text):
        self.answer(status, (FRAME % text).encode())

    def key(self):
        """Read every time, so a new key works at once and the old password stops."""
        try:
            web = brain.web_settings()
        except brain.Stop:
            web = None
        if not web:
            self.say(500, "Web není nastavený. Spusť setup.py s --web.")
        return web and web["klic"]

    def do_POST(self):
        key, length = self.key(), self.headers.get("Content-Length", "")
        if not key:
            return
        if not re.fullmatch(r"\d{1,4}", length, re.A):
            return self.say(400, "Tohle není heslo.")
        typed = parse_qs(self.rfile.read(int(length)).decode("utf-8", "replace")).get("heslo", [""])[0]
        if not same(typed.strip(), password(key)):
            return self.say(401, LOGIN % "Heslo nesedí, zkus to znovu")
        self.answer(303, Location="/", Set_Cookie=f"mapa={digest(f'cookie {key}')}; Path=/; Max-Age=31536000; HttpOnly; Secure; SameSite=Lax")

    def do_GET(self):
        key = self.key()
        if not key:
            return
        cookie = re.search(r"(?:^|;\s*)mapa=([^;]*)", self.headers.get("Cookie", ""))
        if not same(cookie[1] if cookie else "", digest(f"cookie {key}")):
            return self.say(401, LOGIN % "Heslo k mapě")
        try:
            _, page, pictures = self.server.page()
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return self.say(404, "Mapa tu ještě není. Spusť /ingest.")
        name = unquote(self.path.split("?")[0])[1:]
        if not name:
            return self.answer(200, page, Content_Encoding="gzip")
        if name not in pictures:
            return self.say(404, "Tady nic není.")
        file = brain.full(self.server.base.parent / name)
        try:
            stat = file.stat()
            tag = f'"{stat.st_mtime_ns:x}-{stat.st_size:x}"'
            known = tag in self.headers.get("If-None-Match", "")
            data = b"" if known else file.read_bytes()
        except OSError:
            return self.say(404, "Obrázek tu není.")
        # private: Cloudflare must never keep a picture, it would give it away without the password
        self.answer(304 if known else 200, data, TYPES[file.suffix.lower()], ETag=tag, Cache_Control="private, no-cache",
                    Content_Security_Policy="sandbox; default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:")

    do_HEAD = do_GET


def main():
    try:
        web = brain.web_settings()
        Server((web or {}).get("port", brain.PORT), Path(__file__).resolve().parents[1]).serve_forever()
    except (OSError, brain.Stop) as e:          # it runs already, or the key file is broken; finish says so too
        print(f"Web neběží: {e}")
        return 1
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
