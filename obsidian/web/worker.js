// The private website of the second brain, for Cloudflare Workers (free plan). Paste it into the dashboard editor.
// It needs a KV namespace bound as MAPA and a secret KLIC, which setup.py makes.
// With "Authorization: Bearer KLIC": PUT /mapa (the page, gzip), GET /seznam (names of the pictures), PUT and DELETE /o/<name>.
// For people: GET / and /o/<name> after the password. It is made from KLIC and can only read; both are too long to guess.

const hash = async text =>
  [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)))]
    .map(byte => byte.toString(16).padStart(2, "0")).join("");
const same = async (a, b) => await hash(`compare ${a}`) === await hash(`compare ${b}`);

const HEADERS = {
  "Cache-Control": "no-store",
  "Referrer-Policy": "no-referrer",
  "X-Content-Type-Options": "nosniff",
  "X-Frame-Options": "DENY",
  "X-Robots-Tag": "noindex, nofollow"
};
const html = (status, text, more = {}) =>
  new Response(text, { status, headers: { ...HEADERS, "Content-Type": "text/html; charset=utf-8", ...more } });
const page = body => `<!doctype html><html lang="cs"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Second brain</title><style>body{background:#16171a;color:#ddd;font:18px system-ui;display:grid;place-content:center;min-height:90vh;gap:12px;padding:0 16px}
input,button{font:inherit;padding:10px;border-radius:6px;border:1px solid #555;background:#222;color:#eee;box-sizing:border-box;width:100%;margin-top:10px}</style>${body}</html>`;
const login = note => page(`<form method="post" action="/"><label>${note}
<input type="password" name="heslo" autocomplete="current-password" autofocus required></label><button>Otevřít mapu</button></form>
<script>if (location.hash.length > 1) { document.forms[0].heslo.value = location.hash.slice(1); history.replaceState(null, "", "/"); document.forms[0].submit(); }</script>`);
const TYPES = { svg: "image/svg+xml", png: "image/png", jpg: "image/jpeg", jpeg: "image/jpeg", gif: "image/gif", webp: "image/webp", avif: "image/avif", bmp: "image/bmp" };

export default {
  async fetch(request, env) {
    const { pathname } = new URL(request.url), { method } = request;
    const picture = /^\/o\/([0-9a-f]{32}\.(\w+))$/.exec(pathname);
    if (picture && !Object.hasOwn(TYPES, picture[2])) return html(404, page("Tady nic není."));
    if (!env.KLIC || env.KLIC.length < 32 || !env.MAPA) return html(500, page("Web ještě není nastavený: chybí KLIC nebo MAPA."));

    if (pathname === "/mapa" || pathname === "/seznam" || method === "PUT" || method === "DELETE") {
      if (!await same(request.headers.get("Authorization") || "", `Bearer ${env.KLIC}`)) return html(401, "Klíč nesedí.");
      if (method === "GET" && pathname === "/seznam") {
        const names = [];
        for (let cursor, done = false; !done;) {
          const part = await env.MAPA.list({ prefix: "o/", cursor });
          names.push(...part.keys.map(key => key.name.slice(2)));
          ({ cursor, list_complete: done } = part);
        }
        return Response.json(names, { headers: HEADERS });
      }
      if (method === "DELETE" && picture) { await env.MAPA.delete(`o/${picture[1]}`); return html(200, "Smazáno."); }
      if (method !== "PUT" || !(picture || pathname === "/mapa")) return html(404, "Tady nic není.");
      const body = await request.arrayBuffer(), start = new Uint8Array(body, 0, Math.min(2, body.byteLength));
      if (body.byteLength > 25 * 1024 * 1024) return html(413, "Moc velké, vejde se 25 MB.");
      if (!picture && (start[0] !== 0x1f || start[1] !== 0x8b)) return html(400, "Čekám stránku v gzipu.");
      await env.MAPA.put(picture ? `o/${picture[1]}` : "mapa", body);
      return html(200, "Uloženo.");
    }
    if (pathname !== "/" && !picture) return html(404, page("Tady nic není."));

    const password = (await hash(`heslo ${env.KLIC}`)).slice(0, 24);
    const ticket = await hash(`cookie ${env.KLIC}`);
    if (method === "POST" && !picture) {
      const typed = String((await request.formData().catch(() => new FormData())).get("heslo") || "");
      if (!await same(typed.trim(), password)) return html(401, login("Heslo nesedí, zkus to znovu"));
      return html(303, "", { Location: "/", "Set-Cookie": `mapa=${ticket}; Path=/; Max-Age=31536000; HttpOnly; Secure; SameSite=Lax` });
    }
    if (method !== "GET" && method !== "HEAD") return html(405, "", { Allow: "GET, HEAD, POST" });

    const cookie = /(?:^|;\s*)mapa=([^;]*)/.exec(request.headers.get("Cookie") || "")?.[1] || "";
    if (!await same(cookie, ticket)) return html(401, login("Heslo k mapě"));
    if (picture) {
      const stored = await env.MAPA.get(`o/${picture[1]}`, "stream");      // the name is the hash of the content, so it never changes
      return stored ? new Response(stored, { headers: { ...HEADERS, "Content-Type": TYPES[picture[2]], "Content-Security-Policy": "sandbox; default-src 'none'; style-src 'unsafe-inline'; img-src data:; font-src data:",
        "Cache-Control": "private, max-age=31536000, immutable" } }) : html(404, "Obrázek tu není.");
    }
    const stored = await env.MAPA.get("mapa", "stream");
    if (!stored) return html(404, page("Mapa tu ještě není. Spusť /ingest."));
    return new Response(stored, { encodeBody: "manual",
      headers: { ...HEADERS, "Content-Type": "text/html; charset=utf-8", "Content-Encoding": "gzip" } });
  }
};
