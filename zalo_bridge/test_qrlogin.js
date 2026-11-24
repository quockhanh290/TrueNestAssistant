// Test chấp nhận ZALOQRFIX (docs/design/zaloqrfix-2026-11-24.md, F1 + F2). Viết trước khi có code, Codex không sửa.
// Chạy: node zalo_bridge/test_qrlogin.js  -> in "N/N pass", mã thoát 0 khi xanh.
// FakeZalo chép đúng cách zca-js 2.2.0 (dist/apis/loginQR.js + dist/zalo.js trên VPS) gọi callback.
"use strict";
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");

const tests = [];
function test(name, fn) { tests.push({ name, fn }); }

// zca-js 2.2.0: LoginQRCallbackEventType (numeric enum, with reverse keys like TypeScript emits)
const EventType = {};
["QRCodeGenerated", "QRCodeExpired", "QRCodeScanned", "QRCodeDeclined", "GotLoginInfo"].forEach((k, i) => {
  EventType[EventType[k] = i] = k;
});

const PNG = Buffer.concat([Buffer.from([0x89, 0x50, 0x4e, 0x47]), Buffer.from("QR-FIX-PAYLOAD")]);
const CREDS = { cookie: [{ key: "zpw_sek", value: "c-SECRET" }], imei: "imei-1", userAgent: "UA/1" };
const API = { me: "api" };

class FakeZalo {
  constructor(script) { this.script = script; this.calls = []; }
  loginQR(options, callback) {
    this.calls.push({ options, argc: callback.length });
    return new Promise((resolve, reject) => {
      const actions = {
        retry: () => reject(new Error("retry not expected")),
        abort: () => reject(Object.assign(new Error("aborted"), { name: "ZaloApiLoginQRAborted" })),
      };
      const run = async () => {
        for (const step of this.script) {
          if (step === "generated") {
            callback({ type: EventType.QRCodeGenerated,
              data: { code: "c1", image: PNG.toString("base64"), options: {} }, actions });
          } else if (step === "generated-prefixed") {
            callback({ type: EventType.QRCodeGenerated,
              data: { code: "c1", image: "data:image/png;base64," + PNG.toString("base64") }, actions });
          } else if (step === "scanned") {
            callback({ type: EventType.QRCodeScanned, data: { avatar: "a", display_name: "n" }, actions });
          } else if (step === "expired") {
            callback({ type: EventType.QRCodeExpired, data: null, actions });
            return;                                   // zca-js waits for retry/abort from the callback
          } else if (step === "declined") {
            callback({ type: EventType.QRCodeDeclined, data: { code: "c1" }, actions });
            return;
          } else if (step === "login") {
            callback({ type: EventType.GotLoginInfo, data: { ...CREDS }, actions: null });
            resolve(API);
            return;
          } else if (step === "login-no-info") {
            resolve(API);
            return;
          }
          await new Promise((r) => setImmediate(r));
        }
      };
      void run();
    });
  }
}

function mod() { return require("./qrlogin.js"); }

// ---------------------------------------------------------------- F1
test("F1 QRCodeGenerated (one event argument, data.image) reaches onQr as the PNG bytes", async () => {
  const shown = [];
  const z = new FakeZalo(["generated", "scanned", "login"]);
  const out = await mod().loginWithQr(z, EventType, async (png) => { shown.push(png); });
  assert.strictEqual(shown.length, 1, "onQr must be called once per generated QR");
  assert.ok(Buffer.isBuffer(shown[0]) && shown[0].equals(PNG), "onQr must receive the decoded PNG bytes");
  assert.strictEqual(out.api, API);
  assert.deepStrictEqual(out.creds, CREDS, "creds come from the GotLoginInfo event: {cookie, imei, userAgent}");
});

test("F1 an image still carrying the data: prefix is decoded too", async () => {
  const shown = [];
  await mod().loginWithQr(new FakeZalo(["generated-prefixed", "login"]), EventType, async (p) => { shown.push(p); });
  assert.ok(shown[0] && shown[0].equals(PNG));
});

test("F1 expired QR aborts, so pairing fails instead of hanging", async () => {
  const shown = [];
  const t = Date.now();
  await assert.rejects(mod().loginWithQr(new FakeZalo(["generated", "expired"]), EventType, async (p) => { shown.push(p); }));
  assert.strictEqual(shown.length, 1);
  assert.ok(Date.now() - t < 2000);
});

test("F1 declined QR aborts", async () => {
  await assert.rejects(mod().loginWithQr(new FakeZalo(["generated", "scanned", "declined"]), EventType, async () => {}));
});

test("F1 a login without GotLoginInfo is refused (nothing usable to save)", async () => {
  await assert.rejects(mod().loginWithQr(new FakeZalo(["generated", "login-no-info"]), EventType, async () => {}));
});

test("F1 an onQr failure does not break the login", async () => {
  const out = await mod().loginWithQr(new FakeZalo(["generated", "login"]), EventType,
    async () => { throw new Error("show failed"); });
  assert.strictEqual(out.api, API);
});

test("F1 qrlogin.js never writes files or logs", () => {
  const src = fs.readFileSync(path.join(__dirname, "qrlogin.js"), "utf8");
  assert.ok(!/writeFile|createWriteStream|appendFile|console\.(log|info|warn|error)/.test(src));
});

// ---------------------------------------------------------------- F2
test("F2 bridge.js pairs through qrlogin.js and saves {cookie, imei, userAgent}, not getContext()", () => {
  const src = fs.readFileSync(path.join(__dirname, "bridge.js"), "utf8");
  assert.ok(/require\(["']\.\/qrlogin\.js["']\)/.test(src), "bridge.js must require ./qrlogin.js");
  assert.ok(/loginWithQr\(/.test(src));
  assert.ok(!/getContext/.test(src), "credentials must not come from getContext()");
  assert.ok(!/QR_GENERATED|qrCode/.test(src), "the old (event, data) / qrCode handling must be gone");
});

(async () => {
  let pass = 0;
  for (const t of tests) {
    try { await t.fn(); pass += 1; console.log("PASS", t.name); }
    catch (e) { console.log("FAIL", t.name, "-", (e && e.message || String(e)).split("\n")[0]); }
  }
  console.log(`${pass}/${tests.length} pass`);
  process.exit(pass === tests.length ? 0 : 1);
})();
