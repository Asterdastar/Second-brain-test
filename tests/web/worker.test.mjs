// node --test tests/web : the website's code against a made-up KV
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { gzipSync, gunzipSync } from "node:zlib";
import { test } from "node:test";
import { readFileSync } from "node:fs";

const source = readFileSync(new URL("../../obsidian/web/worker.js", import.meta.url));
const worker = (await import(`data:text/javascript;base64,${source.toString("base64")}`)).default;
const KLIC = "k".repeat(43), URL_ = "https://mapa.example.workers.dev/";
const password = createHash("sha256").update(`heslo ${KLIC}`).digest("hex").slice(0, 24);
const fresh = () => {
  const kept = new Map();
  const MAPA = { put: async (k, v) => void kept.set(k, v), get: async k => kept.has(k) ? new Blob([kept.get(k)]).stream() : null, delete: async k => void kept.delete(k),
    list: async ({ prefix, cursor = 0 }) => { const all = [...kept.keys()].filter(k => k.startsWith(prefix)); // two at a time, as KV gives long lists in parts
      return { keys: all.slice(cursor, cursor + 2).map(name => ({ name })), cursor: cursor + 2, list_complete: cursor + 2 >= all.length }; } };
  const ask = (method, { path = "", headers, body } = {}) => worker.fetch(new Request(URL_ + path, { method, headers, body }), { KLIC, MAPA });
  return { kept, ask };
};
const upload = (ask, text, key = KLIC) => ask("PUT", { path: "mapa", headers: { Authorization: `Bearer ${key}` }, body: gzipSync(text) });
const signIn = (ask, heslo) => ask("POST", { body: new URLSearchParams({ heslo }) });

test("the page is shown only after the password", async () => {
  const { ask } = fresh();
  assert.equal((await upload(ask, "<p>tajné</p>")).status, 200);
  for (const headers of [{}, { Cookie: "mapa=" }, { Cookie: `mapa=${password}` }, { Cookie: `mapa=${KLIC}` }]) {
    const closed = await ask("GET", { headers });
    assert.equal(closed.status, 401);
    assert.doesNotMatch(await closed.text(), /tajné/);
  }
  const signed = await signIn(ask, ` ${password} `);
  assert.equal(signed.status, 303);
  const cookie = signed.headers.get("Set-Cookie");
  assert.match(cookie, /HttpOnly; Secure; SameSite=Lax/);
  const open = await ask("GET", { headers: { Cookie: `x=1; ${cookie.split(";")[0]}` } });
  assert.equal(open.status, 200);
  assert.equal(open.headers.get("Cache-Control"), "no-store");
  assert.equal(gunzipSync(Buffer.from(await open.arrayBuffer())).toString(), "<p>tajné</p>");
});

test("a wrong password or key changes nothing", async () => {
  const { kept, ask } = fresh();
  for (const wrong of ["", "x", KLIC, password.slice(1)]) assert.equal((await signIn(ask, wrong)).status, 401);
  for (const wrong of ["", "x", password]) assert.equal((await upload(ask, "a", wrong)).status, 401);
  assert.equal((await ask("PUT", { path: "mapa", headers: { Authorization: `Bearer ${KLIC}` }, body: "not gzip" })).status, 400);
  assert.equal(kept.size, 0);
});

test("pictures: only with the key in, only after the password out, never as a page of their own", async () => {
  const { ask } = fresh(), auth = { Authorization: `Bearer ${KLIC}` }, names = ["a", "b", "c"].map(c => `${c.repeat(32)}.svg`);
  assert.equal((await ask("PUT", { path: `o/${names[0]}`, body: "x" })).status, 401);
  for (const name of names) assert.equal((await ask("PUT", { path: `o/${name}`, headers: auth, body: "<svg/>" })).status, 200);
  assert.equal((await ask("GET", { path: "seznam" })).status, 401);
  assert.deepEqual(await (await ask("GET", { path: "seznam", headers: auth })).json(), names);
  const cookie = (await signIn(ask, password)).headers.get("Set-Cookie").split(";")[0];
  assert.equal((await ask("GET", { path: `o/${names[0]}` })).status, 401);
  const open = await ask("GET", { path: `o/${names[0]}`, headers: { Cookie: cookie } });
  assert.equal(open.headers.get("Content-Type"), "image/svg+xml");
  assert.match(open.headers.get("Content-Security-Policy"), /^sandbox;/);
  for (const headers of [{}, { Cookie: cookie }]) assert.equal((await ask("DELETE", { path: `o/${names[0]}`, headers })).status, 401);
  assert.equal((await ask("DELETE", { path: `o/${names[0]}`, headers: auth })).status, 200);
  assert.equal((await ask("GET", { path: `o/${names[0]}`, headers: { Cookie: cookie } })).status, 404);
  for (const path of ["o/x.svg", `o/${"a".repeat(32)}.html`, "o/../mapa", "neco"]) assert.notEqual((await ask("PUT", { path, headers: auth, body: "x" })).status, 200);
});

test("anything else is refused, and a missing setting is said", async () => {
  const { ask } = fresh();
  assert.equal((await ask("GET", { path: "x" })).status, 404);
  assert.equal((await ask("DELETE")).status, 401);
  assert.equal((await ask("PATCH")).status, 405);
  assert.equal((await worker.fetch(new Request(URL_), {})).status, 500);
  assert.equal((await worker.fetch(new Request(URL_), { KLIC: "krátký", MAPA: {} })).status, 500);
});
