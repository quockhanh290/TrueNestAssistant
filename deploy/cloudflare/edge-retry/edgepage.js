// EDGEPAGE (Khanh yeu cau 10/12/2026): khi Worker thu het 6 lan van loi, nguoi dung thay man bao cua TrueNest, khong phai trang loi Cloudflare.
//
// CAU CHU TAM, CHO KHANH DUYET (TEXTS ben duoi, vi + en). Khong de chu cuoi cung o day cho toi khi Khanh duyet.
// Trang tu chua: CSS noi tuyen, phong he thong (khong phong ngoai, khong anh ngoai); chi nap telegram-web-app.js de ready()/expand() trong Telegram.
//
// MAU: chep gia tri bo `cl` (sang + toi) tu webapp/static/v3/tokens.css vao PALETTE. Day la NGOAI LE cua luat "mau chi di qua tokens.css":
// Worker la mot goi trien khai rieng tren Cloudflare, khong doc duoc tokens.css khi may chu goc dang chet (chinh luc nay trang nay moi hien).
// Test (tests/test_edge_retry_10_12.py) so PALETTE voi tokens.css de bat lech.

export const PALETTE = {
  light: { bg: "#f5f4ee", surface: "#fbfaf6", line: "#d9d5c7", ink: "#141413", ink2: "#4a4943", primary: "#b5502d", onPrimary: "#ffffff" },
  dark: { bg: "#1f1e1d", surface: "#282725", line: "#46443f", ink: "#faf9f5", ink2: "#b8b5a9", primary: "#d97757", onPrimary: "#1f0f08" },
};

export const RETRY_AFTER_SECONDS = 15;
export const AUTO_RETRY_SECONDS = 20;     // 15-30 giay: du cho ban duong ham doi, khong don dap may chu

export const TEXTS = {
  vi: {
    title: "TrueNest đang kết nối lại",
    body: "Chờ vài giây hoặc bấm Thử lại. Dữ liệu của bạn không mất.",
    help: "Nếu lâu quá, nhắn /hotro trong chat bot TrueNest để được hỗ trợ.",
    button: "Thử lại",
    auto: "Tự thử lại sau",
    seconds: "giây",
  },
  en: {
    title: "TrueNest is reconnecting",
    body: "Wait a few seconds or tap Try again. Your data is safe.",
    help: "If it takes too long, send /hotro in the TrueNest bot chat for help.",
    button: "Try again",
    auto: "Retrying in",
    seconds: "s",
  },
};

// Ngon ngu: ?lang=vi|en tren URL (cach /s/, landing, premium da dung), roi Accept-Language, mac dinh vi.
export function pickLang(url, acceptLanguage) {
  let q = "";
  try { q = new URL(url).searchParams.get("lang") || ""; } catch (e) { q = ""; }
  if (q === "vi" || q === "en") return q;
  const first = (acceptLanguage || "").trim().toLowerCase().split(/[,;]/)[0];
  return first.startsWith("en") ? "en" : "vi";
}

function esc(s) {
  return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}

function vars(p) {
  return `--bg:${p.bg};--surface:${p.surface};--line:${p.line};--ink:${p.ink};--ink2:${p.ink2};--primary:${p.primary};--on-primary:${p.onPrimary}`;
}

export function htmlPage(lang) {
  const t = TEXTS[lang] || TEXTS.vi;
  return `<!DOCTYPE html>
<html lang="${lang === "en" ? "en" : "vi"}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="color-scheme" content="light dark">
<meta name="robots" content="noindex">
<title>${esc(t.title)}</title>
<style>
:root{${vars(PALETTE.light)}}
@media (prefers-color-scheme: dark){:root{${vars(PALETTE.dark)}}}
*{box-sizing:border-box}
html,body{margin:0;min-height:100%;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;-webkit-text-size-adjust:100%}
main{min-height:100vh;display:flex;align-items:center;justify-content:center;padding:max(24px,env(safe-area-inset-top)) 24px max(24px,env(safe-area-inset-bottom))}
.card{width:100%;max-width:360px;background:var(--surface);border:1px solid var(--line);border-radius:20px;padding:32px 24px;text-align:center}
.mark{width:56px;height:56px;border-radius:16px;background:var(--primary);color:var(--on-primary);display:inline-flex;align-items:center;justify-content:center;margin-bottom:20px}
h1{font-size:20px;line-height:1.3;margin:0 0 10px;font-weight:700}
p{margin:0 0 12px;font-size:15px;line-height:1.5;color:var(--ink2)}
button{appearance:none;border:0;cursor:pointer;width:100%;margin-top:12px;padding:14px 16px;border-radius:14px;background:var(--primary);color:var(--on-primary);font:inherit;font-size:16px;font-weight:600;-webkit-user-select:none;user-select:none}
.auto{margin:14px 0 0;font-size:13px;color:var(--ink2)}
.dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--primary);margin-right:8px;animation:p 1.2s ease-in-out infinite}
@keyframes p{0%,100%{opacity:.25}50%{opacity:1}}
@media (prefers-reduced-motion: reduce){.dot{animation:none}}
</style>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
</head>
<body>
<main>
<div class="card" role="status" aria-live="polite">
<div class="mark" aria-hidden="true"><svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 11.5 12 5l8 6.5"/><path d="M6.5 10.5V19h11v-8.5"/></svg></div>
<h1>${esc(t.title)}</h1>
<p>${esc(t.body)}</p>
<p>${esc(t.help)}</p>
<button type="button" id="retry">${esc(t.button)}</button>
<p class="auto"><span class="dot"></span>${esc(t.auto)} <span id="n">${AUTO_RETRY_SECONDS}</span> ${esc(t.seconds)}</p>
</div>
</main>
<script>
(function(){
  try{var w=window.Telegram&&window.Telegram.WebApp;if(w){w.ready();w.expand();}}catch(e){}
  var left=${AUTO_RETRY_SECONDS},n=document.getElementById("n");
  function go(){location.reload();}
  document.getElementById("retry").addEventListener("click",go);
  setInterval(function(){left-=1;if(left<=0){go();return;}n.textContent=left;},1000);
})();
</script>
</body>
</html>`;
}

export const JSON_BODY = '{"error":"service_unavailable","retry":true}';
export const JSON_BODY_NO_RETRY = '{"error":"service_unavailable","retry":false}';

const COMMON = { "Cache-Control": "no-store", "Retry-After": String(RETRY_AFTER_SECONDS) };

export function htmlResponse(lang, retries) {
  return new Response(htmlPage(lang), { status: 503, headers: { ...COMMON, "Content-Type": "text/html; charset=utf-8", "X-Edge-Retry": String(retries) } });
}

// retry=false khi yeu cau ghi khong co Idempotency-Key: ban than loi co the da toi may chu, client khong nen tu gui lai.
export function jsonResponse(retries, retry = true) {
  return new Response(retry ? JSON_BODY : JSON_BODY_NO_RETRY, { status: 503, headers: { ...COMMON, "Content-Type": "application/json", "X-Edge-Retry": String(retries) } });
}
