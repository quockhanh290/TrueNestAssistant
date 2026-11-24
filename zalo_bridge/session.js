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

function errorTag(err) {
  const name = err && typeof err.name === "string" && err.name ? err.name : "Error";
  const code = err && (typeof err.code === "string" || typeof err.code === "number")
    ? `:${String(err.code).slice(0, 40)}` : "";
  if (name === "ZaloApiError") {
    const message = err && typeof err.message === "string"
      ? scrub(err.message).replace(/[\r\n\t]/g, " ").slice(0, 80) : "";
    return `${name}${code}${message ? `: ${message}` : ""}`;
  }
  return `${name}${code}`;
}

function classifyLoginError(err) {
  return err && err.name === "ZaloApiError"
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

function watchListener(api, deps) {
  let closedCount = 0;
  let connected = false;
  let outageSince = deps.now();
  let outageNotified = false;
  let lastCode = "none";

  function notify(text) {
    try {
      void Promise.resolve(deps.notifyOps(text)).catch(() => {});
    } catch { /* ops notification is best-effort */ }
  }

  api.listener.on("connected", () => {
    deps.log("zalo listener connected");
    connected = true;
    closedCount = 0;
    outageNotified = false;
  });
  api.listener.on("disconnected", (code) => {
    deps.log(`zalo listener disconnected code=${code}`);
    connected = false;
    outageSince = deps.now();
    outageNotified = false;
    lastCode = code === undefined || code === null ? "none" : String(code);
  });
  api.listener.on("closed", (code, reason) => {
    deps.log(`zalo listener closed code=${code}`);
    connected = false;
    outageSince = deps.now();
    outageNotified = false;
    lastCode = code === undefined || code === null ? "none" : String(code);
    if (needsVerification(reason)) {
      notify(VERIFY_NOTICE);
      return;
    }
    if (code === 3000 || code === 3003) {
      notify(`Cầu Zalo bị ngắt (đăng nhập Zalo Web ở nơi khác?) — mã ${code}`);
      return;
    }
    const delay = backoffMs(closedCount);
    closedCount += 1;
    deps.setTimer(() => api.listener.start({ retryOnClose: true }), delay);
  });
  api.listener.on("error", (err) => {
    deps.log(`zalo listener error ${errorTag(err)}`);
  });

  api.listener.start({ retryOnClose: true });
  const watchdog = deps.setIntervalFn(() => {
    if (!connected && !outageNotified && deps.now() - outageSince > 120000) {
      outageNotified = true;
      notify(`Cầu Zalo không có kết nối tới Zalo quá 2 phút — mã ${lastCode}`);
    }
  }, 30000);

  return { stop() { deps.clearIntervalFn(watchdog); } };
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
