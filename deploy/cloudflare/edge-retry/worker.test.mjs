// Chay: node --test deploy/cloudflare/edge-retry/worker.test.mjs   (khong goi mang: fetch + dong ho gia)
import test from "node:test";
import assert from "node:assert/strict";
import { handle, RETRY_DELAYS_MS, MAX_BODY_BYTES } from "./worker.js";

const URL_ = "https://staging.truenest.vn/api/x";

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

test("GET: all attempts throw -> 502 from the Worker with the count", async () => {
  const p = plan(["net"]);
  const res = await run(new Request(URL_), p);
  assert.equal(res.status, 502);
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
