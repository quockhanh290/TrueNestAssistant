"use strict";
// ZALOQR Q1: in-memory QR state + local-only HTTP server (127.0.0.1) for the admin page.
// Spec: docs/design/zaloqr-2026-11-23.md. The QR lives only in memory; never written or logged.
const crypto = require("node:crypto");
const http = require("node:http");

const HOST = "127.0.0.1";

function bridgeKey(token) {
  return crypto.createHmac("sha256", String(token)).update("truenest-zalo-qr-v1").digest("hex");
}

function createQrState({ now = Date.now, ttlMs = 60000 } = {}) {
  let status = "unpaired";
  let qr = null; // {id, png, shownAt}
  let seq = 0;

  function live() {
    if (qr && now() - qr.shownAt >= ttlMs) qr = null;
    return qr;
  }
  return {
    setStatus(s) {
      status = s;
      if (s === "paired") qr = null;
    },
    show(png) {
      seq += 1;
      qr = { id: seq, png: Buffer.from(png), shownAt: now() };
      status = "pairing";
      return seq;
    },
    hide(id) {
      if (qr && qr.id === id) qr = null;
    },
    snapshot() {
      const cur = status === "paired" ? null : live();
      if (!cur) return { status, qr_png_b64: null, expires_in_s: null };
      const left = Math.ceil((cur.shownAt + ttlMs - now()) / 1000);
      return { status, qr_png_b64: cur.png.toString("base64"), expires_in_s: Math.max(left, 1) };
    },
  };
}

function keyOk(given, key) {
  const a = Buffer.from(String(given || ""));
  const b = Buffer.from(String(key || ""));
  if (a.length !== b.length || b.length === 0) return false;
  return crypto.timingSafeEqual(a, b);
}

function createQrServer({ state, key, startPairing, log = () => {} }) {
  function send(res, code, obj) {
    const body = JSON.stringify(obj);
    res.writeHead(code, {
      "Content-Type": "application/json",
      "Cache-Control": "no-store",
      "Content-Length": Buffer.byteLength(body),
    });
    res.end(body);
  }
  const server = http.createServer((req, res) => {
    if (!keyOk(req.headers["x-bridge-key"], key)) return send(res, 403, { error: "forbidden" });
    const url = String(req.url || "").split("?")[0];
    if (req.method === "GET" && url === "/zalo/qr") return send(res, 200, state.snapshot());
    if (req.method === "POST" && url === "/zalo/pair") {
      const s = state.snapshot().status;
      if (s === "unpaired" || s === "failed") {
        state.setStatus("pairing");
        try {
          Promise.resolve(startPairing()).catch(() => { state.setStatus("failed"); });
        } catch {
          state.setStatus("failed");
        }
        return send(res, 202, { status: "pairing" });
      }
      return send(res, 200, state.snapshot());
    }
    return send(res, 404, { error: "not_found" });
  });
  return {
    server,
    listen(port) {
      return new Promise((resolve, reject) => {
        server.once("error", reject);
        server.listen(port, HOST, () => {
          server.removeListener("error", reject);
          log("Zalo QR server listening on 127.0.0.1");
          resolve({ port: server.address().port });
        });
      });
    },
    close() {
      return new Promise((resolve) => server.close(() => resolve()));
    },
  };
}

module.exports = { bridgeKey, createQrState, createQrServer };
