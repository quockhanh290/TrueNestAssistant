# MULTI page map — round 1

Approved exceptions (23/10/2026 and owner decision 05/11/2026):

- Path A, listing first: Quản lý căn → Chọn để gửi → tick/selection → Tiếp → client → review → Gửi cho khách (6 taps from the board flow; owner accepted the extra tap on 05/11).
- Path B, client first: Quản lý khách → client → Căn hợp → pick → Gửi n căn cho khách → review → Gửi cho khách (6 taps from the hub).
- No-client send: from the board, Chọn để gửi → tick/selection → Tiếp → Gửi không chọn khách (4 taps from the board); it skips review.
- Hub client shortcut: Khách cần căn row → `/clients/:id/matches` (1 tap); one pick → Gửi 1 căn cho khách → review (3 taps from the hub), while two picks take 4 taps.
- Listing actions are counted to the screen where the action starts: hub → Quản lý căn → listing row → detail with Gọi / Hẹn xem is 2 taps from the hub (3 raw taps including the action itself).

The main action is the app-drawn actionbar button. There is no tab bar or FAB.

Routes: choose-client is `/v2/send/clients`; review is `/v2/send/review`. Neither route accepts a startapp code. Direct entry without selected listings returns to `/v2/listings`.
