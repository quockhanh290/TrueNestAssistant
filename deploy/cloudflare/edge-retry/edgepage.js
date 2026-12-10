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

// LOGO THUONG HIEU: chep nguyen landing/static/favicon.svg (o bo goc dat set #b5502d + mai nha + 3 duong cong to chim trang), chi them width/height 56.
// NGOAI LE mau: #b5502d va #ffffff la mau thuong hieu co dinh cua logo, giong o che do sang va toi (khong qua token), cung ly do voi PALETTE.
export const LOGO_SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="56" height="56" role="img" aria-label="TrueNest"><rect width="64" height="64" rx="16" fill="#b5502d"/><g transform="translate(32 32) scale(0.904) translate(-32 -32)"><path d="M12.00 22.00 L32.00 8.00 L52.00 22.00" fill="none" stroke="#ffffff" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M14.10 32.50 Q32.00 37.50 49.90 32.50" fill="none" stroke="#ffffff" stroke-width="4.5" stroke-linecap="round"/><path d="M16.20 43.00 Q32.00 48.00 47.80 43.00" fill="none" stroke="#ffffff" stroke-width="4.5" stroke-linecap="round" opacity="0.82"/><path d="M18.30 53.50 Q32.00 58.50 45.70 53.50" fill="none" stroke="#ffffff" stroke-width="4.5" stroke-linecap="round" opacity="0.64"/></g></svg>';

export const RETRY_AFTER_SECONDS = 15;
export const AUTO_RETRY_SECONDS = 20;     // 15-30 giay: du cho ban duong ham doi, khong don dap may chu

export const TEXTS = {
  vi: {
    title: "TrueNest đang kết nối lại",
    body: "Chờ vài giây hoặc bấm Thử lại.",
    help: "Nếu lâu quá, nhắn /hotro trong chat bot TrueNest để được hỗ trợ.",
    button: "Thử lại",
    auto: "Tự thử lại sau",
    seconds: "giây",
  },
  en: {
    title: "TrueNest is reconnecting",
    body: "Wait a few seconds or tap Try again.",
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
.mark{width:56px;height:56px;display:block;margin:0 auto 20px}.mark svg{display:block}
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
<div class="mark">${LOGO_SVG}</div>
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
