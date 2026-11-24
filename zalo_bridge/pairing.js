"use strict";

async function pair(deps) {
  const {
    adminId, loginQR, sendPhoto, deleteMessage, saveCredentials,
    log = () => {}, setTimer = setTimeout, maxQr = 3, deleteAfterMs = 60000,
  } = deps;
  if (!adminId || typeof sendPhoto !== "function") {
    return { ok: false, reason: "no_admin_channel" };
  }

  let currentId = null;
  let qrCount = 0;
  let tooMany = false;

  async function remove(id) {
    if (id === null || id === undefined || typeof deleteMessage !== "function") return;
    try { await deleteMessage(adminId, id); }
    catch { log("Khong xoa duoc tin QR Zalo."); }
    if (currentId === id) currentId = null;
  }

  try {
    const api = await loginQR(async (png) => {
      qrCount += 1;
      if (qrCount > maxQr) {
        tooMany = true;
        await remove(currentId);
        return;
      }
      await remove(currentId);
      const sent = await sendPhoto(
        adminId,
        png,
        "Quét mã Zalo bằng tài khoản phụ. Mã sẽ bị xoá sau 60 giây.",
      );
      currentId = sent.message_id;
      const id = currentId;
      setTimer(() => { void remove(id); }, deleteAfterMs);
    });
    if (tooMany) return { ok: false, reason: "too_many_qr" };
    await remove(currentId);
    await saveCredentials(api);
    return { ok: true, api };
  } catch {
    await remove(currentId);
    return { ok: false, reason: tooMany ? "too_many_qr" : "login_failed" };
  }
}

module.exports = { pair };
