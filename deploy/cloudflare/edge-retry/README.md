# edge-retry (EDGERETRY, Khanh duyet 10/12/2026)

Cloudflare Worker thu lai o bien de nguoi dung khong thay loi 5-10 giay khi duong ham doi ban (cong HA do duoc 1 lan 502).

- `worker.js`: logic. GET/HEAD thu lai toi 6 lan (0,5 / 1 / 2 / 3 / 4 / 5 giay, tong >= 15 giay) khi 502/503/504/520-530 hoac loi fetch. POST/PUT/DELETE/PATCH
  chi thu lai khi 530 (Cloudflare khong noi duoc duong ham: yeu cau chua toi may chu) hoac loi ket noi, HOAC co `Idempotency-Key`
  (may chu nho key 24 gio). Than duoc dem lai nguyen byte (chu ky webhook Telegram/Meta khong doi); than > 1 MB hoac chunked (anh
  tai len) khong dem, gui mot lan. Them `X-Edge-Retry: n`. Khong cache, khong doi header bao mat. WebSocket chuyen thang.
- `edgepage.js` (EDGEPAGE): thu het 6 lan van loi (5xx Cloudflare khong co than JSON cua app, hoac loi fetch) thi tra man bao TrueNest:
  yeu cau HTML -> trang tu chua (CSS noi tuyen, phong he thong, vi/en theo `?lang=` roi Accept-Language, mau bo `cl` sang/toi theo
  prefers-color-scheme, nut Thu lai + tu thu lai sau 20 giay, telegram-web-app.js ready()/expand()) ma 503 + Retry-After 15 + no-store;
  `/api/...` -> `{"error":"service_unavailable","retry":true}` 503 (retry:false cho lenh ghi khong co key). JSON that cua may chu di thang.
  CAU CHU CUA TRANG la CAU TAM cho Khanh duyet (TEXTS trong edgepage.js). Anh duyet: `ui/mock-edgepage-2026-12-10/`.
- `wrangler.toml`: route `staging.truenest.vn/*` va `app.truenest.vn/*` deu bat (Khanh 10/12). Route prod co hieu luc khi DNS proxied cua app.truenest.vn ton tai; sau cat chuyen chay cong HA voi `--env prod`.
  Gia dinh zone la `truenest.vn`: sai thi sua `zone_name`.
- `worker.test.mjs`: test Node (khong goi mang): `node --test worker.test.mjs`; pytest bao boc o `tests/test_edge_retry_10_12.py`.

## Deploy (Khanh tu dan token)
```powershell
cd deploy\cloudflare\edge-retry
$env:CLOUDFLARE_API_TOKEN = '<token Workers Scripts:Edit + Workers Routes:Edit>'   # chi trong phien PowerShell nay
.\deploy.ps1 -Check     # test Node + wrangler --dry-run (khong dung Cloudflare)
.\deploy.ps1            # deploy that
Remove-Item Env:CLOUDFLARE_API_TOKEN
```
Go bo: Cloudflare dashboard > Workers & Pages > truenest-edge-retry > xoa route (hoac `npx wrangler delete`).
Kiem sau deploy: `curl -sI https://staging.truenest.vn/api/health` co `X-Edge-Retry: 0`; roi chay cong HA (`deploy/vps/tunnel_ha_check.sh`).

## Gioi han da biet / chua kiem
- Worker KHONG doi ket qua khi may chu tra 500/4xx that. Webhook POST khong co key chi duoc gui lai khi 530/loi ket noi.
- `cf.cacheTtlByStatus` (-1 = khong cache) chua kiem tren Cloudflare that; Cache Rules cua zone van co the uu tien.
- Worker them mot chang va tinh vao so luot goi cua goi Workers; chua do muc dung thuc te. Zone `truenest.vn` la gia dinh.
