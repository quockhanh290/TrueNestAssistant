// Chay: node --test deploy/cloudflare/edge-retry/worker.test.mjs   (khong goi mang: fetch + dong ho gia)
import test from "node:test";
import assert from "node:assert/strict";
import { handle, RETRY_DELAYS_MS, MAX_BODY_BYTES } from "./worker.js";

const URL_ = "https://staging.truenest.vn/x/data";

function plan(steps) {
  const calls = [];
  const sleeps = [];
  const fetchFn = async (req) => {
    const step = steps[Math.min(calls.length, steps.length - 1)];
    const body = req.body === null ? null : Buffer.from(await req.clone().arrayBuffer()).toString("utf8");
    calls.push({ method: req.method, body, headers: Object.fromEntries(req.headers) });
    if (step === "net") throw new TypeError("fetch failed");
    return new Response(step[1] ?? "", { status: step[0] });
  };
  return { calls, sleeps, fetchFn, sleepFn: async (ms) => { sleeps.push(ms); } };
}

const run = (req, p) => handle(req, p.fetchFn, p.sleepFn);

test("GET: 502 once then 200 -> 1 retry, header 1, waited 500ms", async () => {
  const p = plan([[502], [200, "ok"]]);
  const res = await run(new Request(URL_), p);
  assert.equal(res.status, 200);
  assert.equal(res.headers.get("X-Edge-Retry"), "1");
  assert.deepEqual(p.sleeps, [500]);
  assert.equal(await res.text(), "ok");
});

test("GET: fetch error then 200", async () => {
  const p = plan(["net", [200]]);
  const res = await run(new Request(URL_), p);
  assert.equal(res.status, 200);
  assert.equal(res.headers.get("X-Edge-Retry"), "1");
});

test("GET: every retryable status 502,503,504,520..530 is retried", async () => {
  for (const status of [502, 503, 504, 520, 521, 522, 523, 524, 525, 526, 527, 528, 529, 530]) {
    const p = plan([[status], [200]]);
    const res = await run(new Request(URL_), p);
    assert.equal(res.status, 200, String(status));
  }
});

test("GET: 6 retries then the last answer is returned, waits 0.5/1/2/3/4/5s", async () => {
  const p = plan([[502]]);
  const res = await run(new Request(URL_), p);
  assert.equal(res.status, 502);
  assert.equal(p.calls.length, 7);
  assert.deepEqual(p.sleeps, RETRY_DELAYS_MS);
  assert.equal(res.headers.get("X-Edge-Retry"), "6");
  assert.ok(RETRY_DELAYS_MS.reduce((a, b) => a + b, 0) >= 15000);   // phu cua so 5-10 giay do duoc
});

test("GET: 404 / 403 / 500 / 200 are never retried", async () => {
  for (const status of [200, 301, 403, 404, 500, 501]) {
    const p = plan([[status], [200]]);
    const res = await run(new Request(URL_, { redirect: "manual" }), p);
    assert.equal(res.status, status);
    assert.equal(p.calls.length, 1, String(status));
    assert.equal(res.headers.get("X-Edge-Retry"), "0");
  }
});

test("GET (no Accept): all attempts throw -> short 503 from the Worker with the count", async () => {
  const p = plan(["net"]);
  const res = await run(new Request(URL_), p);
  assert.equal(res.status, 503);
  assert.equal(res.headers.get("X-Edge-Retry"), "6");
  assert.equal(p.calls.length, 7);
});

test("POST without key: 502 is NOT retried (request may have reached the server)", async () => {
  const p = plan([[502], [200]]);
  const res = await run(new Request(URL_, { method: "POST", body: "{\"a\":1}", headers: { "Content-Length": "7" } }), p);
  assert.equal(res.status, 502);
  assert.equal(p.calls.length, 1);
});

test("POST without key: 530 (never reached) IS retried with the identical body", async () => {
  const p = plan([[530], [530], [200]]);
  const res = await run(new Request(URL_, { method: "POST", body: "{\"a\":1}", headers: { "Content-Length": "7", "X-Telegram-Bot-Api-Secret-Token": "s3" } }), p);
  assert.equal(res.status, 200);
  assert.equal(p.calls.length, 3);
  assert.deepEqual(p.calls.map((c) => c.body), ["{\"a\":1}", "{\"a\":1}", "{\"a\":1}"]);
  assert.equal(p.calls[2].headers["x-telegram-bot-api-secret-token"], "s3");   // header (signature) khong doi
  assert.equal(res.headers.get("X-Edge-Retry"), "2");
});

test("POST without key: fetch error (connect) is retried", async () => {
  const p = plan(["net", [200]]);
  const res = await run(new Request(URL_, { method: "POST", body: "x", headers: { "Content-Length": "1" } }), p);
  assert.equal(res.status, 200);
  assert.equal(p.calls.length, 2);
});

test("POST with Idempotency-Key: 502/504 retried, same key and body each time", async () => {
  const p = plan([[502], [504], [200, "{}"]]);
  const res = await run(new Request(URL_, { method: "POST", body: "{\"z\":2}",
    headers: { "Idempotency-Key": "k-1", "Content-Length": "7" } }), p);
  assert.equal(res.status, 200);
  assert.equal(p.calls.length, 3);
  assert.ok(p.calls.every((c) => c.headers["idempotency-key"] === "k-1" && c.body === "{\"z\":2}"));
});

test("PUT / DELETE follow the same rule as POST", async () => {
  for (const method of ["PUT", "DELETE", "PATCH"]) {
    const p = plan([[502], [200]]);
    const res = await run(new Request(URL_, { method, body: "{}", headers: { "Content-Length": "2" } }), p);
    assert.equal(res.status, 502, method);
    assert.equal(p.calls.length, 1, method);
  }
});

test("large body (> limit) is sent once, never buffered or retried", async () => {
  const p = plan([[530], [200]]);
  const big = new Uint8Array(MAX_BODY_BYTES + 1);
  const res = await run(new Request(URL_, { method: "POST", body: big, headers: { "Content-Length": String(big.length), "Idempotency-Key": "k" } }), p);
  assert.equal(res.status, 530);
  assert.equal(p.calls.length, 1);
});

test("response headers of the origin are kept and only X-Edge-Retry is added", async () => {
  const fetchFn = async () => new Response("x", { status: 200, headers: { "Content-Security-Policy": "default-src 'self'", "Set-Cookie": "a=b" } });
  const res = await handle(new Request(URL_), fetchFn, async () => {});
  assert.equal(res.headers.get("Content-Security-Policy"), "default-src 'self'");
  assert.equal(res.headers.get("Set-Cookie"), "a=b");
  assert.equal(res.headers.get("X-Edge-Retry"), "0");
});

// ---- EDGEPAGE ----
import { pickLang, htmlPage, PALETTE, TEXTS, RETRY_AFTER_SECONDS, AUTO_RETRY_SECONDS } from "./edgepage.js";

const HTML_REQ = (url = "https://staging.truenest.vn/v3/", headers = {}) => new Request(url, { headers: { Accept: "text/html,application/xhtml+xml", ...headers } });

test("EDGEPAGE: HTML request that keeps failing -> TrueNest page, 503, Retry-After, no store", async () => {
  const p = plan([[530, "error code: 1033"]]);
  const res = await run(HTML_REQ(), p);
  assert.equal(res.status, 503);
  assert.equal(res.headers.get("Retry-After"), String(RETRY_AFTER_SECONDS));
  assert.match(res.headers.get("Content-Type"), /text\/html/);
  assert.equal(res.headers.get("Cache-Control"), "no-store");
  assert.equal(res.headers.get("X-Edge-Retry"), "6");
  const html = await res.text();
  assert.ok(html.includes(TEXTS.vi.title) && html.includes(TEXTS.vi.button));
  assert.ok(!html.includes("1033"), "khong lo noi dung trang loi Cloudflare");
});

test("EDGEPAGE: page is self-contained (no external css/font/img) and talks to Telegram + auto retries", async () => {
  const html = htmlPage("vi");
  const external = [...html.matchAll(/(?:src|href)="(https?:[^"]+)"/g)].map((m) => m[1]);
  assert.deepEqual(external, ["https://telegram.org/js/telegram-web-app.js"]);
  assert.ok(!/@import|url\(|<link /.test(html));
  assert.ok(html.includes("w.ready()") && html.includes("w.expand()"));
  assert.ok(html.includes("location.reload") && html.includes(`var left=${AUTO_RETRY_SECONDS}`));
  assert.ok(AUTO_RETRY_SECONDS >= 15 && AUTO_RETRY_SECONDS <= 30);
  assert.ok(html.includes("prefers-color-scheme: dark") && html.includes(PALETTE.light.primary) && html.includes(PALETTE.dark.primary));
});

test("EDGEPAGE: language from ?lang, then Accept-Language, default vi", async () => {
  assert.equal(pickLang("https://x/s/abc?lang=en", "vi-VN"), "en");
  assert.equal(pickLang("https://x/s/abc?lang=vi", "en-US"), "vi");
  assert.equal(pickLang("https://x/v3/", "en-GB,en;q=0.9"), "en");
  assert.equal(pickLang("https://x/v3/", "vi-VN,vi;q=0.9,en;q=0.8"), "vi");
  assert.equal(pickLang("https://x/v3/", ""), "vi");
  assert.equal(pickLang("https://x/s/abc?lang=ko", "ko-KR"), "vi");       // chi vi/en
  const p = plan([[502, "<html>Bad gateway</html>"]]);
  const res = await run(HTML_REQ("https://staging.truenest.vn/s/abc", { "Accept-Language": "en-US,en;q=0.9" }), p);
  const html = await res.text();
  assert.ok(html.includes(TEXTS.en.title) && html.includes('lang="en"') && !html.includes(TEXTS.vi.title));
});

test("EDGEPAGE: /api/ request that keeps failing -> JSON 503 retry:true (GET) ", async () => {
  const p = plan([[502, "<html>Bad gateway</html>"]]);
  const res = await run(new Request("https://staging.truenest.vn/api/listings", { headers: { Accept: "text/html" } }), p);
  assert.equal(res.status, 503);
  assert.match(res.headers.get("Content-Type"), /application\/json/);
  assert.deepEqual(await res.json(), { error: "service_unavailable", retry: true });
  assert.equal(res.headers.get("Retry-After"), String(RETRY_AFTER_SECONDS));
});

test("EDGEPAGE: /api/ POST without key that got 502 -> retry:false (may have reached the server); with key -> retry:true", async () => {
  let p = plan([[502, "<html>x</html>"]]);
  let res = await run(new Request("https://staging.truenest.vn/api/x", { method: "POST", body: "{}", headers: { "Content-Length": "2" } }), p);
  assert.equal(res.status, 503);
  assert.deepEqual(await res.json(), { error: "service_unavailable", retry: false });
  assert.equal(p.calls.length, 1);
  p = plan([[502, "<html>x</html>"]]);
  res = await run(new Request("https://staging.truenest.vn/api/x", { method: "POST", body: "{}", headers: { "Content-Length": "2", "Idempotency-Key": "k" } }), p);
  assert.deepEqual(await res.json(), { error: "service_unavailable", retry: true });
});

test("EDGEPAGE: fetch errors on /api/ -> JSON 503", async () => {
  const p = plan(["net"]);
  const res = await run(new Request("https://staging.truenest.vn/api/health"), p);
  assert.equal(res.status, 503);
  assert.deepEqual(await res.json(), { error: "service_unavailable", retry: true });
});

test("EDGEPAGE: a real JSON answer from the app (502 bill_send_failed) passes through untouched", async () => {
  const fetchFn = async () => new Response('{"error":"bill_send_failed"}', { status: 502, headers: { "Content-Type": "application/json" } });
  const res = await handle(new Request("https://staging.truenest.vn/api/bill", { method: "POST", body: "{}", headers: { "Content-Length": "2" } }), fetchFn, async () => {});
  assert.equal(res.status, 502);
  assert.deepEqual(await res.json(), { error: "bill_send_failed" });
});

test("EDGEPAGE: successful pages and 404/500 HTML are never replaced", async () => {
  for (const status of [200, 404, 500]) {
    const p = plan([[status, "<html>real</html>"]]);
    const res = await run(HTML_REQ(), p);
    assert.equal(res.status, status);
    assert.equal(await res.text(), "<html>real</html>");
  }
});

test("EDGEPAGE: assets (not html, not api) keep the origin result", async () => {
  const p = plan([[502, "x"]]);
  const res = await run(new Request("https://staging.truenest.vn/v3/app.js", { headers: { Accept: "*/*" } }), p);
  assert.equal(res.status, 502);
});

test("EDGEPAGE: palette equals webapp/static/v3/tokens.css cl light and dark", async () => {
  const { readFileSync } = await import("node:fs");
  const css = readFileSync(new URL("../../../webapp/static/v3/tokens.css", import.meta.url), "utf8").replace(/\r\n/g, "\n");
  const block = (head) => css.slice(css.indexOf(head), css.indexOf("}", css.indexOf(head)));
  const light = block(':root,\n:root[data-palette="cl"]{');
  const dark = block(':root[data-scheme="dark"],\n:root[data-palette="cl"][data-scheme="dark"]{');
  const get = (b, name) => new RegExp(`--b-${name}:(#[0-9a-fA-F]{6})`).exec(b)[1].toLowerCase();
  for (const [mode, b] of [["light", light], ["dark", dark]]) {
    const P = PALETTE[mode];
    assert.equal(P.bg, get(b, "bg")); assert.equal(P.surface, get(b, "surface")); assert.equal(P.line, get(b, "line"));
    assert.equal(P.ink, get(b, "ink")); assert.equal(P.ink2, get(b, "ink-2"));
    assert.equal(P.primary, get(b, "primary")); assert.equal(P.onPrimary, get(b, "on-primary"));
  }
});

test("EDGEPAGE: real TrueNest logo inlined (same as landing/static/favicon.svg) and body text trimmed", async () => {
  const { readFileSync } = await import("node:fs");
  const fav = readFileSync(new URL("../../../landing/static/favicon.svg", import.meta.url), "utf8").trim();
  const inner = fav.replace(/^<svg[^>]*>/, "").replace(/<\/svg>$/, "");
  for (const lang of ["vi", "en"]) {
    const html = htmlPage(lang);
    assert.ok(html.includes(inner), "logo svg noi dung khop favicon.svg");
    assert.ok(html.includes('fill="#b5502d"'));
  }
  assert.equal(TEXTS.vi.body, "Chờ vài giây hoặc bấm Thử lại.");
  assert.equal(TEXTS.en.body, "Wait a few seconds or tap Try again.");
  assert.ok(!htmlPage("vi").includes("không mất") && !htmlPage("en").includes("data is safe"));
});
