// Test chấp nhận ZALOQR (đặc tả docs/design/zaloqr-2026-11-23.md, Q1 + Q2). Viết trước khi có code, Codex không sửa.
// Chạy: node zalo_bridge/test_qr.js  -> in "N/N pass", mã thoát 0 khi xanh.
"use strict";
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const http = require("node:http");

const tests = [];
function test(name, fn) { tests.push({ name, fn }); }

const TOKEN = "123456:TEST-token";
const VECTOR = "521a3c2393bd8f62e0547b2b0502000bb970efebd5f7e1a610bf54c99d41198b";
const PNG = Buffer.concat([Buffer.from([0x89, 0x50, 0x4e, 0x47]), Buffer.from("QR-SECRET-PAYLOAD-0001")]);

function mod() { return require("./qrserver.js"); }

function clock() {
  const c = { t: 1_000_000 };
  c.now = () => c.t;
  return c;
}

function req(port, method, p, key) {
  return new Promise((resolve, reject) => {
    const headers = key === undefined ? {} : { "X-Bridge-Key": key };
    const r = http.request({ host: "127.0.0.1", port, method, path: p, headers }, (res) => {
      let body = "";
      res.setEncoding("utf8");
      res.on("data", (d) => { body += d; });
      res.on("end", () => {
        let json = null;
        try { json = JSON.parse(body); } catch { /* not json */ }
        resolve({ code: res.statusCode, headers: res.headers, body, json });
      });
    });
    r.on("error", reject);
    r.end();
  });
}

async function withServer(opts, fn) {
  const { createQrState, createQrServer, bridgeKey } = mod();
  const c = clock();
  const state = createQrState({ now: c.now, ttlMs: 60000 });
  state.setStatus("unpaired");
  const calls = { pair: 0 };
  const logs = [];
  const srv = createQrServer({
    state, key: bridgeKey(TOKEN),
    startPairing: () => { calls.pair++; return new Promise(() => {}); },
    log: (m) => logs.push(String(m)),
    ...(opts || {}),
  });
  const { port } = await srv.listen(0);
  try { await fn({ port, state, calls, clock: c, logs, key: bridgeKey(TOKEN) }); }
  finally { await srv.close(); }
}

// ---------------------------------------------------------------- Q1 khoá chung
test("Q1 bridgeKey is HMAC-SHA256(token, 'truenest-zalo-qr-v1') — same vector as the Python side", () => {
  assert.strictEqual(mod().bridgeKey(TOKEN), VECTOR);
});

// ---------------------------------------------------------------- Q1 trạng thái QR
test("Q1 show() exposes the QR as base64 with a countdown, status pairing", () => {
  const c = clock();
  const s = mod().createQrState({ now: c.now, ttlMs: 60000 });
  s.setStatus("unpaired");
  assert.strictEqual(s.snapshot().qr_png_b64, null);
  s.show(PNG);
  const snap = s.snapshot();
  assert.strictEqual(snap.status, "pairing");
  assert.strictEqual(snap.qr_png_b64, PNG.toString("base64"));
  assert.ok(snap.expires_in_s > 0 && snap.expires_in_s <= 60, String(snap.expires_in_s));
});

test("Q1 the QR disappears by itself after ttl even if nobody calls hide()", () => {
  const c = clock();
  const s = mod().createQrState({ now: c.now, ttlMs: 60000 });
  s.show(PNG);
  c.t += 60001;
  const snap = s.snapshot();
  assert.strictEqual(snap.qr_png_b64, null);
  assert.strictEqual(snap.expires_in_s, null);
});

test("Q1 hide(old id) never removes a newer QR; hide(current id) removes it", () => {
  const c = clock();
  const s = mod().createQrState({ now: c.now, ttlMs: 60000 });
  const a = s.show(PNG);
  const PNG2 = Buffer.concat([PNG, Buffer.from("-2")]);
  const b = s.show(PNG2);
  assert.notStrictEqual(a, b);
  s.hide(a);
  assert.strictEqual(s.snapshot().qr_png_b64, PNG2.toString("base64"));
  s.hide(b);
  assert.strictEqual(s.snapshot().qr_png_b64, null);
});

test("Q1 status paired hides any QR", () => {
  const c = clock();
  const s = mod().createQrState({ now: c.now, ttlMs: 60000 });
  s.show(PNG);
  s.setStatus("paired");
  const snap = s.snapshot();
  assert.strictEqual(snap.status, "paired");
  assert.strictEqual(snap.qr_png_b64, null);
});

// ---------------------------------------------------------------- Q1 máy chủ cục bộ
test("Q1 server listens on 127.0.0.1 only", async () => {
  const { createQrState, createQrServer, bridgeKey } = mod();
  const srv = createQrServer({ state: createQrState({}), key: bridgeKey(TOKEN), startPairing: () => {} });
  await srv.listen(0);
  try {
    const addr = srv.server ? srv.server.address() : null;
    if (addr) assert.strictEqual(addr.address, "127.0.0.1");
  } finally { await srv.close(); }
  const src = fs.readFileSync(path.join(__dirname, "qrserver.js"), "utf8");
  assert.ok(/["']127\.0\.0\.1["']/.test(src), "host 127.0.0.1 not fixed in qrserver.js");
  assert.ok(!/0\.0\.0\.0|["']::["']/.test(src), "qrserver.js must not bind all interfaces");
});

test("Q1 missing or wrong key -> 403 without QR and without starting pairing", async () => {
  await withServer(null, async ({ port, state, calls }) => {
    state.show(PNG);
    for (const k of [undefined, "", "deadbeef", VECTOR.slice(0, -1) + "0"]) {
      const g = await req(port, "GET", "/zalo/qr", k);
      assert.strictEqual(g.code, 403, `GET key=${k}`);
      assert.ok(!g.body.includes(PNG.toString("base64")), "QR leaked on 403");
      const p = await req(port, "POST", "/zalo/pair", k);
      assert.strictEqual(p.code, 403, `POST key=${k}`);
    }
    assert.strictEqual(calls.pair, 0);
  });
});

test("Q1 GET /zalo/qr with the key returns the snapshot, JSON, no-store", async () => {
  await withServer(null, async ({ port, state, key }) => {
    state.show(PNG);
    const g = await req(port, "GET", "/zalo/qr", key);
    assert.strictEqual(g.code, 200);
    assert.ok(/application\/json/.test(g.headers["content-type"] || ""));
    assert.ok(/no-store/.test(g.headers["cache-control"] || ""), "Cache-Control no-store missing");
    assert.strictEqual(g.json.status, "pairing");
    assert.strictEqual(g.json.qr_png_b64, PNG.toString("base64"));
  });
});

test("Q1 POST /zalo/pair starts pairing once; a second POST while pairing does not start again", async () => {
  await withServer(null, async ({ port, calls, key }) => {
    const a = await req(port, "POST", "/zalo/pair", key);
    assert.strictEqual(a.code, 202);
    assert.strictEqual(a.json.status, "pairing");
    const b = await req(port, "POST", "/zalo/pair", key);
    assert.strictEqual(b.code, 200);
    assert.strictEqual(calls.pair, 1);
  });
});

test("Q1 POST /zalo/pair when already paired does nothing; after failed it starts again", async () => {
  await withServer(null, async ({ port, state, calls, key }) => {
    state.setStatus("paired");
    const a = await req(port, "POST", "/zalo/pair", key);
    assert.strictEqual(a.code, 200);
    assert.strictEqual(a.json.status, "paired");
    assert.strictEqual(calls.pair, 0);
    state.setStatus("failed");
    const b = await req(port, "POST", "/zalo/pair", key);
    assert.strictEqual(b.code, 202);
    assert.strictEqual(calls.pair, 1);
  });
});

test("Q1 unknown path -> 404", async () => {
  await withServer(null, async ({ port, key }) => {
    assert.strictEqual((await req(port, "GET", "/zalo/other", key)).code, 404);
  });
});

test("Q1 neither the server log nor console ever contains the QR bytes/base64", async () => {
  const seen = [];
  const orig = { log: console.log, error: console.error, warn: console.warn, info: console.info };
  for (const k of Object.keys(orig)) console[k] = (...a) => seen.push(a.map(String).join(" "));
  try {
    await withServer(null, async ({ port, state, key, logs }) => {
      state.show(PNG);
      await req(port, "GET", "/zalo/qr", key);
      await req(port, "GET", "/zalo/qr", "bad");
      await req(port, "POST", "/zalo/pair", key);
      seen.push(...logs);
    });
  } finally { Object.assign(console, orig); }
  const all = seen.join("\n");
  assert.ok(!all.includes(PNG.toString("base64")) && !all.includes("QR-SECRET-PAYLOAD"), "QR in logs");
});

// ---------------------------------------------------------------- Q2 bridge.js nối dây
test("Q2 bridge.js uses qrserver.js, shows the QR through it, never writes a QR file", () => {
  const src = fs.readFileSync(path.join(__dirname, "bridge.js"), "utf8");
  assert.ok(/require\(["']\.\/qrserver(\.js)?["']\)/.test(src), "qrserver.js not required");
  assert.ok(/createQrServer\s*\(/.test(src) && /\.show\s*\(/.test(src), "QR not shown through the QR state");
  assert.ok(/ZALO_BRIDGE_PORT/.test(src), "port env not read");
  assert.ok(!/zalo-qr\.png|writeFile[^\n]*(png|qr)/i.test(src), "QR written to disk");
});

test("Q2 bridge.js no longer exits when there is no session (waits for the admin page)", () => {
  const src = fs.readFileSync(path.join(__dirname, "bridge.js"), "utf8");
  assert.ok(!/pairing stopped[^\n]*\n[^\n]*process\.exit/i.test(src), "still exits after a failed pairing");
  assert.ok(/Quản trị › Cầu Zalo/.test(src), "lost-session notice must point to Quản trị › Cầu Zalo");
});

(async () => {
  let pass = 0;
  for (const t of tests) {
    try { await t.fn(); pass++; console.log("ok  ", t.name); }
    catch (e) { console.log("FAIL", t.name, "\n     ", (e && e.message || String(e)).split("\n")[0]); }
  }
  console.log(`${pass}/${tests.length} pass`);
  process.exit(pass === tests.length ? 0 : 1);
})();
