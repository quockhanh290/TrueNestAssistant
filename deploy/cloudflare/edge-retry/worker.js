// EDGERETRY (Khanh duyet 10/12/2026): Cloudflare Worker thu lai o bien khi duong ham doi ban (Cloudflare can ~5-10 giay moi bo
// duoc ket noi cua ban bi treo; cong HA do duoc 1 lan 502). Nguoi dung khong duoc thay loi trong khoang do.
//
// Luat:
//  - GET/HEAD: gap 502/503/504/520-530 hoac loi fetch -> thu lai toi 6 lan, cho 0,5 / 1 / 2 / 3 / 4 / 5 giay (tong cho 15,5 giay + thoi gian tung lan).
//  - POST/PUT/DELETE/PATCH: CHI thu lai khi chac yeu cau chua toi may chu (530 = Cloudflare khong noi duoc duong ham, hoac loi fetch
//    luc ket noi), HOAC request co header Idempotency-Key (may chu nho key 24 gio va tra lai ket qua cu khi trung).
//    Than request duoc dem lai (arrayBuffer) de gui lai nguyen byte (chu ky webhook Telegram/Meta khong doi). Than > MAX_BODY_BYTES
//    hoac khong co Content-Length (anh tai len, chunked) thi KHONG dem: gui mot lan, khong thu lai (dem anh lon ton bo nho Worker).
//  - Them header X-Edge-Retry: <so lan da thu lai> vao phan hoi de do. Khong cache gi, khong doi header bao mat cua may chu.
//  - WebSocket / Upgrade: chuyen thang, khong thu lai.
//  - EDGEPAGE: thu het van loi (5xx kieu Cloudflare khong co than JSON cua app, hoac loi fetch) thi tra man bao cua TrueNest thay trang loi
//    Cloudflare: yeu cau HTML -> trang tu chua (edgepage.js) ma 503 + Retry-After; /api/... -> JSON {"error":"service_unavailable","retry":true}.
//    Phan hoi JSON that cua may chu (vd 502 bill_send_failed) di thang, khong bi thay.
// Logic thuan (khong goi mang) nam o handle(); Node test chay no voi fetch gia (worker.test.mjs).

// 0,5+1+2+3+4+5 = 15,5 giay cho + thoi gian tung lan: phu >= 15 giay. Cong HA do Cloudflare mat 5-10 giay moi bo ket noi cua ban bi treo;
// cua so 6,5 giay cu ngan hon do. Khanh yeu cau 0 loi (10/12), nen lay ~2 lan cua so do cho du bien an toan.
import { pickLang, htmlResponse, jsonResponse } from "./edgepage.js";

export const RETRY_DELAYS_MS = [500, 1000, 2000, 3000, 4000, 5000];
export const MAX_BODY_BYTES = 1024 * 1024;
const SAFE_METHODS = new Set(["GET", "HEAD"]);

export function isRetryableStatus(status) {
  return status === 502 || status === 503 || status === 504 || (status >= 520 && status <= 530);
}

// 530 = Cloudflare khong toi duoc origin (ham khong co ket noi): yeu cau chua toi may chu, an toan de gui lai ca voi POST.
export function neverReachedOrigin(status) {
  return status === 530;
}

function wantsRetry(method, hasKey, outcome) {
  // outcome: {status} hoac {error}
  if (SAFE_METHODS.has(method)) return outcome.error !== undefined || isRetryableStatus(outcome.status);
  if (hasKey) return outcome.error !== undefined || isRetryableStatus(outcome.status);
  return outcome.error !== undefined || neverReachedOrigin(outcome.status);
}

function withRetryHeader(response, n) {
  const headers = new Headers(response.headers);
  headers.set("X-Edge-Retry", String(n));
  return new Response(response.body, { status: response.status, statusText: response.statusText, headers });
}

export async function handle(request, fetchFn = fetch, sleepFn = (ms) => new Promise((r) => setTimeout(r, ms)),
                             delays = RETRY_DELAYS_MS) {
  const method = request.method.toUpperCase();
  const upgrade = (request.headers.get("Upgrade") || "").toLowerCase();
  if (upgrade === "websocket") return fetchFn(request);
  const hasKey = !!request.headers.get("Idempotency-Key");
  let body;           // undefined = khong co than, ArrayBuffer = da dem, null = than khong dem duoc (khong thu lai)
  let bufferable = true;
  if (!SAFE_METHODS.has(method)) {
    const length = request.headers.get("Content-Length");
    if (length === null) {
      bufferable = request.body === null;           // khong than: gui lai duoc; than chunked: khong dem
    } else if (Number(length) > MAX_BODY_BYTES) {
      bufferable = false;
    } else {
      body = await request.arrayBuffer();
    }
  }
  if (!bufferable) {
    // Than lon/chunked: mot lan duy nhat. Loi fetch tra 502 tu Worker de nguoi dung thay trang loi that.
    try {
      return branded(request, await fetchFn(request), 0, hasKey);
    } catch (error) {
      return branded(request, undefined, 0, hasKey);
    }
  }
  const make = () => new Request(request.url, {
    method, headers: request.headers, body: SAFE_METHODS.has(method) ? undefined : body, redirect: "manual",
    cf: { cacheTtlByStatus: { "100-599": -1 } },
  });
  let attempt = 0;
  for (;;) {
    let outcome, response;
    try {
      response = await fetchFn(make());
      outcome = { status: response.status };
    } catch (error) {
      outcome = { error };
    }
    const last = attempt >= delays.length;
    if (!wantsRetry(method, hasKey, outcome) || last) {
      return branded(request, response, attempt, hasKey);
    }
    if (response && response.body) { try { await response.body.cancel(); } catch (e) { /* bo than lan hong */ } }
    await sleepFn(delays[attempt]);
    attempt += 1;
  }
}

function isJson(response) {
  return (response.headers.get("Content-Type") || "").toLowerCase().includes("json");
}

// Quyet dinh phan hoi cuoi cung sau khi het luot thu lai.
function branded(request, response, attempt, hasKey) {
  const failed = !response || (isRetryableStatus(response.status) && !isJson(response));
  if (!failed) return withRetryHeader(response, attempt);
  const url = new URL(request.url);
  const method = request.method.toUpperCase();
  const accept = request.headers.get("Accept") || "";
  if (url.pathname.startsWith("/api/")) {
    if (response && response.body) response.body.cancel().catch(() => {});
    return jsonResponse(attempt, SAFE_METHODS.has(method) || hasKey);
  }
  if (accept.toLowerCase().includes("text/html")) {
    if (response && response.body) response.body.cancel().catch(() => {});
    return htmlResponse(pickLang(request.url, request.headers.get("Accept-Language")), attempt);
  }
  // Tai nguyen khac (js, css, anh, webhook): giu nguyen ket qua goc; neu khong co ket qua thi 503 van ban ngan.
  if (response) return withRetryHeader(response, attempt);
  return new Response("Service unavailable", { status: 503, headers: { "Content-Type": "text/plain", "Retry-After": "15", "X-Edge-Retry": String(attempt) } });
}

export default { fetch: (request) => handle(request) };
