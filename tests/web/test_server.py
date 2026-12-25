"""python tests/web/test_server.py - the website's server on a made-up vault, asked over a real connection on a free port."""
import contextlib
import gzip
import http.client
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import quote, urlencode

SCRIPTS = Path(__file__).resolve().parents[2] / "obsidian/scripts"
sys.dont_write_bytecode = True
sys.path.insert(0, str(SCRIPTS))
import brain  # noqa: E402
import server  # noqa: E402

KEY, DRAWING, SECRET = "k" * 43, "_DATA/Nervová soustava #1 100%.svg", "tajné"


class Website(unittest.TestCase):
    def setUp(self):
        self.box = Path(tempfile.mkdtemp(prefix="web-test-"))
        self.addCleanup(shutil.rmtree, self.box, ignore_errors=True)
        self.vault, self.settings = self.box / "Můj vault", self.box / "klíč.json"
        for path, text in ((DRAWING, "<svg/>"), ("_DATA/jiná.svg", SECRET), ("Škola/a.md", SECRET), ("secondbrain/pojmy/ATP.md", SECRET),
                           ("Škola/b.md", SECRET), ("secondbrain/scripts/config.json", SECRET)):
            self.file(path, text)
        self.map("<p>tajné</p>", {"kresba": "../" + quote(DRAWING), "x": "../Škola/b.md", "y": "../../klíč.svg", "z": "https://x.cz/a.svg",
                                      "a": "..\\..\\klíč.svg", "b": "../" + (self.box / "klíč.svg").as_posix(), "c": "..///host/share/x.svg", "d": "../..\\klíč.svg"})
        self.file("../klíč.svg", SECRET)
        self.key(KEY)
        patch = mock.patch.dict(os.environ, {"SECONDBRAIN_WEB": str(self.settings)})
        patch.start()
        self.addCleanup(patch.stop)
        self.web = server.Server(0, self.vault / "secondbrain")
        self.addCleanup(self.web.server_close)
        threading.Thread(target=self.web.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
        self.addCleanup(self.web.shutdown)

    def file(self, path, text):
        path = self.vault / path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def map(self, text, pictures):
        data = json.dumps({"pojmy": {}, "obrazky": pictures}, ensure_ascii=False)
        self.file("secondbrain/mapa.html", text + brain.PLACE.replace("></", f">{data}</"))

    def key(self, key):
        self.settings.write_text(json.dumps({"adresa": "https://mapa.example.cz", "klic": key}), encoding="utf-8")

    def ask(self, method="GET", path="/", body=None, **headers):
        connection = http.client.HTTPConnection("127.0.0.1", self.web.server_port, timeout=10)
        with contextlib.closing(connection):
            connection.putrequest(method, path, skip_accept_encoding=True)
            for name, value in {**headers, **({"Content-Length": len(body)} if body is not None else {})}.items():
                connection.putheader(name.replace("_", "-"), str(value))
            connection.endheaders(body.encode() if body else None)
            answer = connection.getresponse()
            return answer.status, answer.headers, answer.read()

    def sign_in(self, typed):
        return self.ask("POST", body=urlencode({"heslo": typed}))

    def cookie(self):
        status, headers, _ = self.sign_in(f" {server.password(KEY)} ")
        self.assertEqual((status, headers["Location"]), (303, "/"))
        self.assertRegex(headers["Set-Cookie"], "; HttpOnly; Secure; SameSite=Lax$")
        return headers["Set-Cookie"].split(";")[0]

    def test_page_only_after_the_password(self):
        for cookie in ("", "mapa=", f"mapa={server.password(KEY)}", f"mapa={KEY}", "mapa=ě", "x"):
            for path in ("/", "/" + quote(DRAWING), "/" + quote("_DATA/jiná.svg"), "/neco"):       # the same answer, whether it exists or not
                status, headers, data = self.ask(path=path, Cookie=cookie.encode("latin-1", "replace").decode("latin-1"))
                self.assertEqual((status, headers["Cache-Control"]), (401, "no-store, no-transform"))
                self.assertNotIn(SECRET.encode(), data)
                self.assertIn("Heslo k mapě".encode(), data)
        for typed in ("", "x", KEY, server.password(KEY)[1:], "ě" * 20):
            status, headers, _ = self.sign_in(typed)
            self.assertEqual((status, headers["Set-Cookie"]), (401, None))
        status, headers, data = self.ask(Cookie=f"y=1; {self.cookie()}")
        self.assertEqual((status, headers["Cache-Control"], headers["Server"].strip()), (200, "no-store, no-transform", "second-brain"))
        self.assertTrue(gzip.decompress(data).startswith("<p>tajné</p>".encode()))
        self.assertEqual(self.ask("HEAD", Cookie=self.cookie())[2], b"")
        self.assertEqual([self.ask(path=p, Cookie=self.cookie())[0] for p in ("/?x=1", "/?")], [200, 200])

    def test_only_the_pictures_of_the_map(self):
        cookie = self.cookie()
        status, headers, data = self.ask(path="/" + quote(DRAWING), Cookie=cookie)
        self.assertEqual((status, headers["Content-Type"], data), (200, "image/svg+xml", b"<svg/>"))
        self.assertTrue(headers["Content-Security-Policy"].startswith("sandbox;"))
        self.assertTrue(headers["Cache-Control"].startswith("private"))         # or Cloudflare would keep it for everybody
        self.assertEqual(self.ask(path="/" + quote(DRAWING), Cookie=cookie, If_None_Match=headers["ETag"])[::2], (304, b""))
        self.assertEqual(self.ask(path="/" + quote(DRAWING), If_None_Match=headers["ETag"])[0], 401)
        self.file(DRAWING, "<svg>nová</svg>")               # seen without finish
        self.assertEqual(self.ask(path="/" + quote(DRAWING), Cookie=cookie, If_None_Match=headers["ETag"])[0], 200)
        for path in ("_DATA/jiná.svg", "Škola/a.md", "Škola/b.md", "secondbrain/mapa.html", "secondbrain/scripts/config.json", "_DATA/", "_DATA", "../klíč.svg", "../../klíč.svg", "..\\klíč.svg",
                     (self.box / "klíč.svg").as_posix(), "//host/share/x.svg",
                     "_DATA/../Škola/b.md", "_DATA\\jiná.svg", str(self.settings), DRAWING + "/", DRAWING + "\0", "https://x.cz/a.svg"):
            for address in ("/" + quote(path), "/" + quote(path, safe=""), "/" + quote(path).replace(".", "%2e")):
                status, _, data = self.ask(path=address, Cookie=cookie)
                expected = 404 if path != DRAWING else 200
                self.assertEqual(status, expected, address)
                self.assertNotIn(SECRET.encode(), data)
        (self.vault / DRAWING).unlink()
        self.assertEqual(self.ask(path="/" + quote(DRAWING), Cookie=cookie)[0], 404)

    def test_picture_deep_in_folders(self):
        deep = "/".join(["Velmi dlouhý název složky s přednáškou"] * 7) + "/kresba.svg"
        path = brain.full(self.vault / deep)
        os.makedirs(path.parent)
        path.write_text("<svg/>", encoding="utf-8")
        self.addCleanup(shutil.rmtree, brain.full(self.vault), ignore_errors=True)
        self.map("", {"x": "../" + quote(deep)})
        self.assertEqual(self.ask(path="/" + quote(deep), Cookie=self.cookie())[0], 200)

    def test_new_map_and_new_key_without_a_restart(self):
        cookie = self.cookie()
        self.assertEqual(self.ask(Cookie=cookie)[0], 200)
        self.map("<p>druhá mapa</p>", {"j": "../" + quote("_DATA/jiná.svg")})
        self.assertIn("druhá mapa".encode(), gzip.decompress(self.ask(Cookie=cookie)[2]))
        self.assertEqual([self.ask(path="/" + quote(p), Cookie=cookie)[0] for p in (DRAWING, "_DATA/jiná.svg")], [404, 200])
        for broken in ("bez dat", brain.PLACE.replace("></", ">{}</")):
            self.file("secondbrain/mapa.html", broken)
            self.assertEqual(self.ask(Cookie=cookie)[0], 404)
        (self.vault / "secondbrain/mapa.html").unlink()
        self.assertIn("Mapa tu ještě není".encode(), self.ask(Cookie=cookie)[2])
        self.key("n" * 43)
        self.assertEqual((self.ask(Cookie=cookie)[0], self.sign_in(server.password(KEY))[0]), (401, 401))
        for text in ("{", json.dumps({"adresa": "https://x.cz", "klic": ""})):
            self.settings.write_text(text, encoding="utf-8")
            self.assertEqual((self.ask(Cookie=cookie)[0], self.sign_in("")[0]), (500, 500))
        self.settings.unlink()
        self.assertEqual(self.ask(Cookie=cookie)[0], 500)

    def test_nothing_can_be_written_and_odd_requests_do_no_harm(self):
        before = {p: p.read_bytes() for p in self.box.rglob("*") if p.is_file()}
        cookie = self.cookie()
        for method in ("PUT", "DELETE", "PATCH", "OPTIONS"):
            self.assertEqual(self.ask(method, "/" + quote(DRAWING), Cookie=cookie)[0], 501)
        for length in ("", "-1", "99999999999", "1e3", "x"):
            self.assertEqual(self.ask("POST", Content_Length=length)[0], 400)
        for raw in (b"\r\n", b"x\r\n\r\n", b"GET / HTTP/9.9\r\n\r\n", b"GET " + b"a" * 70000, b"POST / HTTP/1.0\r\nContent-Length: 5\r\n\r\nab"):
            with contextlib.suppress(OSError), socket.create_connection(("127.0.0.1", self.web.server_port), timeout=5) as line:
                line.sendall(raw)
                line.shutdown(socket.SHUT_WR)
                line.recv(1000)
        waiting = [socket.create_connection(("127.0.0.1", self.web.server_port)) for _ in range(20)]        # visitors who say nothing
        self.assertEqual(self.ask(Cookie=cookie)[0], 200)
        for line in waiting:
            line.close()
        self.assertEqual(before, {p: p.read_bytes() for p in self.box.rglob("*") if p.is_file()})

    def test_as_a_program(self):
        """Without a window there is no output to write to; only this computer reaches it; a second one ends."""
        with socket.create_server(("127.0.0.1", 0)) as free:
            port = free.getsockname()[1]
        self.settings.write_text(json.dumps({"adresa": "https://x.cz", "klic": KEY, "port": port}), encoding="utf-8")
        for name in ("server.py", "brain.py"):
            shutil.copyfile(SCRIPTS / name, self.vault / "secondbrain/scripts" / name)
        quiet = Path(sys.executable).with_name("pythonw.exe")
        program = [str(quiet if quiet.is_file() else sys.executable), str(self.vault / "secondbrain/scripts/server.py")]
        first = subprocess.Popen(program)
        self.addCleanup(first.wait)
        self.addCleanup(first.kill)
        for _ in range(200):
            if brain.web_runs(port):
                break
        self.assertTrue(brain.web_runs(port))
        self.assertEqual(subprocess.run(program, timeout=20).returncode, 1)
        self.assertTrue(brain.web_runs(port))
        self.assertEqual(self.web.server_address[0], "127.0.0.1")
        self.assertFalse(list(self.vault.rglob("__pycache__")))


if __name__ == "__main__":
    unittest.main()
