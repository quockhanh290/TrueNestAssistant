"use strict";

const path = require("node:path");

const REJECTED_MESSAGES = new Set([
  "Đăng nhập thất bại",
  "Missing required params",
  "Khởi tạo ngữ cảnh thất bại.",
]);

const VERIFY_NOTICE = "Zalo yêu cầu xác thực tài khoản phụ: mở app Zalo trên điện thoại hoàn tất xác thực rồi quét QR lại.";

function scrub(text) {
  return String(text ?? "").replace(/\d{6,}/g, "<num>");
}

function needsVerification(text) {
  return typeof text === "string" && /xác thực|xac thuc|verif|checkpoint/i.test(text);
}

// zca-js 2.2.0 names its error class "ZcaApiError" (Errors/ZaloApiError.js:4); older tags used "ZaloApiError".
function isZaloApiError(err) {
  return !!err && (err.name === "ZcaApiError" || err.name === "ZaloApiError");
}

function errorTag(err) {
  const name = err && typeof err.name === "string" && err.name ? err.name : "Error";
  const code = err && (typeof err.code === "string" || typeof err.code === "number")
    ? `:${String(err.code).slice(0, 40)}` : "";
  if (isZaloApiError(err)) {
    const message = err && typeof err.message === "string"
      ? scrub(err.message).replace(/[\r\n\t]/g, " ").slice(0, 80) : "";
    return `${name}${code}${message ? `: ${message}` : ""}`;
  }
  return `${name}${code}`;
}

function classifyLoginError(err) {
  return isZaloApiError(err)
    && (REJECTED_MESSAGES.has(err.message) || needsVerification(err.message))
    ? "rejected" : "retry";
}

function badCredentialPath(credPath, now) {
  const stamp = new Date(now()).toISOString().replace(/[-:]/g, "").slice(0, 15);
  const ext = path.extname(credPath);
  const base = path.basename(credPath, ext);
  return path.join(path.dirname(credPath), `${base}.bad-${stamp}${ext || ".json"}`);
}

function archiveRejected(credPath, deps) {
  const badPath = badCredentialPath(credPath, deps.now);
  deps.fs.renameSync(credPath, badPath);
  deps.fs.chmodSync(badPath, 0o600);

  const dir = path.dirname(credPath);
  const ext = path.extname(credPath) || ".json";
  const prefix = `${path.basename(credPath, path.extname(credPath))}.bad-`;
  for (const name of deps.fs.readdirSync(dir)) {
    if (name.startsWith(prefix) && name.endsWith(ext) && path.join(dir, name) !== badPath) {
      deps.fs.unlinkSync(path.join(dir, name));
    }
  }
}

async function loginSaved(zalo, credPath, deps) {
  let creds;
  try {
    creds = JSON.parse(deps.fs.readFileSync(credPath, "utf8"));
  } catch (err) {
    try {
      archiveRejected(credPath, deps);
    } catch {
      return { status: "retry", tag: errorTag(err) };
    }
    return { status: "rejected", tag: errorTag(err) };
  }

  try {
    return { api: await zalo.login(creds) };
  } catch (err) {
    const status = classifyLoginError(err);
    if (status === "rejected") {
      try {
        archiveRejected(credPath, deps);
      } catch {
        return { status: "retry", tag: errorTag(err) };
      }
    }
    return {
      status,
      tag: errorTag(err),
      ...(status === "rejected" && needsVerification(err.message) ? { verify: true } : {}),
    };
  }
}

function backoffMs(attempt) {
  const n = Number.isFinite(attempt) ? Math.max(0, Math.floor(attempt)) : 0;
  return Math.min(300000, 5000 * (2 ** n));
}

// zca-js CloseReason: 3000 DuplicateConnection, 3003 KickConnection (docs/design/zalolisten-2026-11-24.md:8).
// ZALOKICK 09/12: zca-js lists 3003 among its own retry codes, so the kick arrives as "disconnected"
// (the library reconnects by itself) and "closed" never fires. Both events must treat these codes as a lost session.
const KICK_CODES = new Set([3000, 3003]);
// Connected then dropped more than FLAP_MAX times inside FLAP_WINDOW_MS = a session Zalo keeps refusing.
const FLAP_MAX = 3;
const FLAP_WINDOW_MS = 30000;

function watchListener(api, deps) {
  let closedCount = 0;
  let dead = false;
  let wasUp = false;
  let drops = [];
  const now = typeof deps.now === "function" ? deps.now : Date.now;

  function giveUp(state, code, tag) {
    if (dead) return;
    dead = true;
    try { api.listener.stop(); } catch { /* best effort: events are ignored from here on anyway */ }
    deps.onState(state, code, tag);
    if (typeof deps.onDead === "function") deps.onDead(state);
  }

  // true when this drop is the one that makes the flapping rule trip (a drop only counts after a "connected")
  function flapped() {
    if (!wasUp) return false;
    wasUp = false;
    const t = now();
    drops = drops.filter((x) => t - x <= FLAP_WINDOW_MS);
    drops.push(t);
    return drops.length > FLAP_MAX;
  }

  api.listener.on("connected", () => {
    if (dead) return;
    deps.log("zalo listener connected");
    closedCount = 0;
    wasUp = true;
    deps.onState("connected", null);
  });
  api.listener.on("disconnected", (code) => {
    if (dead) return;
    deps.log(`zalo listener disconnected code=${code}`);
    if (KICK_CODES.has(code)) { giveUp("kicked", code); return; }
    if (flapped()) { giveUp("lost", code, "listener flapping"); return; }
    deps.onState("connecting", code);
  });
  api.listener.on("closed", (code, reason) => {
    if (dead) return;
    deps.log(`zalo listener closed code=${code}`);
    if (needsVerification(reason)) {
      giveUp("verify", code);
      return;
    }
    if (KICK_CODES.has(code)) {
      giveUp("kicked", code);
      return;
    }
    if (flapped()) { giveUp("lost", code, "listener flapping"); return; }
    deps.onState("connecting", code);
    const delay = backoffMs(closedCount);
    closedCount += 1;
    deps.setTimer(() => { if (!dead) api.listener.start({ retryOnClose: true }); }, delay);
  });
  api.listener.on("error", (err) => {
    deps.log(`zalo listener error ${errorTag(err)}`);
  });

  deps.onState("connecting", null);
  api.listener.start({ retryOnClose: true });

  return { stop() {} };
}

module.exports = {
  scrub,
  needsVerification,
  VERIFY_NOTICE,
  errorTag,
  classifyLoginError,
  backoffMs,
  loginSaved,
  watchListener,
};
