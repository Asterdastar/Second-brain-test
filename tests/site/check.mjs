// Is the site whole and does it start?   node tests/site/check.mjs [--root <folder>] [--port <number>]
//                                                  node tests/site/check.mjs --map <vault>/secondbrain/mapa.html
// Prints one line for each of three points and ends with 0 when all are fine, otherwise with 1.
// Needs Node 24 and an installed Chrome or Edge (or its path in CHROME_PATH), nothing else.
import { spawn } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync, statSync } from "node:fs";
import http from "node:http";
import { tmpdir } from "node:os";
import { delimiter, join, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { parseArgs } from "node:util";

const { values } = parseArgs({ options: { root: { type: "string", default: "." }, port: { type: "string", default: "0" }, map: { type: "string" } } });
const root = resolve(values.root), page = resolve(values.map || join(root, "index.html")), sleep = ms => new Promise(r => setTimeout(r, ms));
let server, chrome, profile, failed = false;
const say = (name, faults) => {
  faults = faults.filter(Boolean);
  if (faults.length) failed = true;
  console.log(faults.length ? `FAULT  ${name}: ${faults.join("; ")}` : `ok     ${name}`);
};

/** What the map has to show: the concepts inside the page, or data.json when there are none. */
function expected() {
  const inside = /<script type="application\/json" id="vaultData">([^<]+)</.exec(readFileSync(page, "utf8"));
  if (!inside) {
    const data = JSON.parse(readFileSync(join(root, "data.json"), "utf8"));
    return { from: "data.json", count: data.concepts.length, more: data.frontier?.length || 0, title: data.concepts[0].title };
  }
  const [[file, text], ...others] = Object.entries(JSON.parse(inside[1]).pojmy);
  const title = (/^name:[ \t]*(\S.*)$/m.exec(text)?.[1] || file.replace(/\.md$/i, "")).replace(/^["'\s]+|["'\s]+$/g, "");
  return { from: "the page", count: others.length + 1, more: 0, title };
}

function serve() {
  server = http.createServer((req, res) => {
    const name = decodeURIComponent(new URL(req.url, "http://x").pathname).slice(1) || "index.html", file = join(root, name);
    if (name === "favicon.ico") return res.writeHead(204).end();
    if (name.includes("..") || !existsSync(file) || !statSync(file).isFile()) return res.writeHead(404).end();
    res.writeHead(200, { "content-type": name.endsWith(".html") ? "text/html; charset=utf-8" : name.endsWith(".svg") ? "image/svg+xml" : "text/plain; charset=utf-8" }).end(readFileSync(file));
  });
  return new Promise((ok, no) => server.once("error", no).listen(Number(values.port), "127.0.0.1", () => ok(`http://127.0.0.1:${server.address().port}/`)));
}

/** Starts the browser and gives back a function that sends it DevTools commands, over a pipe that also ends it with this program. */
function startBrowser(onEvent) {
  const e = process.env, places = process.platform === "win32"
    ? ["Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe"].flatMap(p => [e.PROGRAMFILES, e["PROGRAMFILES(X86)"], e.LOCALAPPDATA].filter(Boolean).map(d => join(d, p)))
    : ["google-chrome", "chromium", "chromium-browser", "microsoft-edge"].flatMap(p => e.PATH.split(delimiter).map(d => join(d, p)));
  const program = e.CHROME_PATH || places.find(p => existsSync(p));
  if (!program) throw new Error("no Chrome or Edge found, put its path into the CHROME_PATH variable");
  profile = mkdtempSync(join(tmpdir(), "site-check-"));
  chrome = spawn(program, ["--headless=new", "--remote-debugging-pipe", `--user-data-dir=${profile}`, "--window-size=1280,800", "--disable-gpu",
    "--no-first-run", "--no-default-browser-check", "--disable-extensions", "--disable-sync", "--disable-background-networking", "--disable-component-update",
    // No address but this computer is found: no fonts, no KaTeX, no AI model.
    "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1", "--no-proxy-server",
    ...(e.CI && process.platform === "linux" ? ["--no-sandbox"] : []), "about:blank"], { stdio: ["ignore", "ignore", "ignore", "pipe", "pipe"], windowsHide: true });
  const waiting = new Map(), broken = () => { for (const w of waiting.values()) w.no(new Error("the browser didn't start or went away")); };
  let last = 0, rest = "";
  chrome.on("error", broken).on("exit", broken);
  chrome.stdio[3].on("error", broken);
  chrome.stdio[4].setEncoding("utf8").on("data", text => {
    const parts = (rest + text).split("\0");
    rest = parts.pop();
    for (const m of parts.map(p => JSON.parse(p))) {
      if (!m.id) { onEvent(m.method, m.params); continue; }
      if (m.error) waiting.get(m.id).no(new Error(m.error.message)); else waiting.get(m.id).ok(m.result);
      waiting.delete(m.id);
    }
  });
  return (method, params = {}, sessionId) => new Promise((ok, no) => {
    waiting.set(++last, { ok, no });
    chrome.stdio[3].write(JSON.stringify({ id: last, method, params, sessionId }) + "\0");
  });
}

// Runs in the page before its own script and only looks. A concept on the map is a circle on a canvas:
// the circles drawn in one go are counted. Change that if the map is ever drawn another way.
function lookout() {
  let drawn = 0, dots = 0, now = null;
  const watch = (type, name, note) => { const own = type.prototype[name]; type.prototype[name] = function (...a) { note(...a); return own.apply(this, a); }; };
  for (const type of [CanvasRenderingContext2D, OffscreenCanvasRenderingContext2D, Path2D]) watch(type, "arc", (x, y) => {
    if (!now) { now = new Set(); queueMicrotask(() => { dots = now.size; now = null; }); }
    now.add(`${x.toFixed(1)} ${y.toFixed(1)}`);
  });
  for (const name of ["clearRect", "fill", "stroke", "drawImage"]) watch(CanvasRenderingContext2D, name, () => { drawn = performance.now(); });
  const seen = el => el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true }) && el.getBoundingClientRect().height > 0;
  const text = el => el.innerText.replace(/\s+/g, " ").trim();
  window.__look = {
    dots: () => dots,
    quiet: () => performance.now() - drawn,
    banner: () => [...document.querySelectorAll("[role=status],[role=alert]")].filter(seen).map(text).join(" "),
    result: title => {
      const el = [...document.querySelectorAll("button,a,li")].find(b => seen(b) && !b.closest("[role=dialog]") && text(b) === title);
      const r = el?.getBoundingClientRect();
      return r ? { x: r.left + r.width / 2, y: r.top + r.height / 2 } : null;
    },
    card: () => [...document.querySelectorAll("[role=dialog]")].filter(seen).map(text).join(" ")
  };
}

async function run() {
  if (!existsSync(page)) throw new Error(`${page} is missing`);
  const address = values.map ? pathToFileURL(page).href : await serve(), errors = new Set();
  const send = startBrowser((method, p) => { // things that can't be fetched are not reported here
    if (method === "Runtime.exceptionThrown") errors.add((p.exceptionDetails.exception?.description || p.exceptionDetails.text).split("\n")[0]);
    if (method === "Runtime.consoleAPICalled" && p.type === "error") errors.add(p.args.map(a => a.description || a.value).join(" ").split("\n")[0]);
  });
  const { targetId } = await send("Target.createTarget", { url: "about:blank" });
  const { sessionId } = await send("Target.attachToTarget", { targetId, flatten: true });
  const tab = (method, params) => send(method, params, sessionId);
  const look = async what => (await tab("Runtime.evaluate", { expression: `window.__look?.${what}`, returnByValue: true })).result.value;
  const until = async (seconds, test) => { for (const end = Date.now() + seconds * 1000; ; await sleep(100)) { const v = await test(); if (v || Date.now() > end) return v; } };
  await tab("Page.enable");
  await tab("Runtime.enable");
  await tab("Page.addScriptToEvaluateOnNewDocument", { source: `(${lookout})()` });
  await tab("Page.navigate", { url: address });
  await until(10, () => look("dots()"));
  const rests = await until(17, async () => await look("quiet()") > 2000);

  const whole = /<\/html>\s*$/i.test(readFileSync(page, "utf8"));
  const paper = (await tab("Runtime.evaluate", { expression: `["md-img", "md-img-inline"].every(c => { const i = document.body.appendChild(new Image()); i.className = c; const b = getComputedStyle(i).backgroundColor; i.remove(); return b === "rgb(255, 255, 255)"; })`, returnByValue: true })).result.value;
  say("the page is whole and starts without an error", [!whole && "the end of the file is missing", !paper && "drawings have no white paper, their dark lines would be lost on the dark page", ...errors]);

  let want = { from: "data.json", count: 0, more: 0 }, unreadable = "";
  try { want = expected(); } catch (e) { unreadable = `the data can't be read (${e.message.split("\n")[0]})`; }
  const dots = await look("dots()") || 0, banner = await look("banner()");
  const right = dots >= want.count && dots <= want.count + want.more + 5; // a few circles are decoration
  say("the map shows all concepts", [unreadable, !unreadable && !right && `it shows ${dots}, ${want.from} has ${want.count}`, banner && `the page says: ${banner}`]);

  const faults = [!dots ? "there is no map" : !rests && "the map is still being drawn after 15 seconds"];
  if (dots && !want.title) faults.push("the search couldn't be tried without data");
  if (dots && want.title) {
    const word = want.title.split(/[^\p{L}\p{N}]+/u).sort((a, b) => b.length - a.length)[0];
    for (const c of word) for (const type of ["keyDown", "keyUp"]) await tab("Input.dispatchKeyEvent", { type, key: c, ...(type === "keyDown" && { text: c }) });
    await sleep(1000); // the results glide to their places
    const at = await until(3, () => look(`result(${JSON.stringify(want.title)})`));
    if (!at) faults.push(`the search doesn't find "${want.title}"`);
    else {
      for (const type of ["mouseMoved", "mousePressed", "mouseReleased"]) await tab("Input.dispatchMouseEvent", { type, ...at, ...(type !== "mouseMoved" && { button: "left", clickCount: 1 }) });
      const card = await until(3, () => look("card()")) || "";
      if (!card.includes(want.title) || card.length < want.title.length + 20) faults.push(`the card "${want.title}" doesn't open or is empty`);
    }
  }
  say("the map comes to rest, the search works and a card opens", faults);
}

const tooLong = sleep(90000).then(() => { throw new Error("it took too long"); });
try { await Promise.race([run(), tooLong]); } catch (e) { say("the check itself", [e.message]); }
if (chrome?.pid && chrome.exitCode === null) { const gone = new Promise(r => chrome.once("exit", r)); chrome.stdio[3].end(); await Promise.race([gone, sleep(5000)]); chrome.kill(); }
for (let i = 0; profile && i < 30; i++) try { rmSync(profile, { recursive: true, force: true }); break; } catch { await sleep(100); }
process.exit(failed ? 1 : 0);
