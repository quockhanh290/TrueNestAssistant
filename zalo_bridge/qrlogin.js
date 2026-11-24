"use strict";

async function loginWithQr(zalo, EventType, onQr) {
  let creds = null;
  let qrWork = Promise.resolve();

  const api = await zalo.loginQR({}, (event) => {
    if (event?.type === EventType.QRCodeGenerated && event.data?.image) {
      const image = String(event.data.image).replace(/^data:[^,]*;base64,/i, "");
      qrWork = qrWork
        .then(() => onQr(Buffer.from(image, "base64")))
        .catch(() => {});
      return qrWork;
    }

    if (event?.type === EventType.GotLoginInfo) {
      const { cookie, imei, userAgent } = event.data || {};
      creds = { cookie, imei, userAgent };
      return undefined;
    }

    if (event?.type === EventType.QRCodeExpired || event?.type === EventType.QRCodeDeclined) {
      return event.actions?.abort();
    }

    return undefined;
  });

  await qrWork;
  if (!creds) throw new Error("Zalo login did not provide credentials");
  return { api, creds };
}

module.exports = { loginWithQr };
