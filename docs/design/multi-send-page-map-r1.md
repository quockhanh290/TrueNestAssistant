# MULTI page map — round 1

Approved exception (23/10/2026):

- Path A, listing first: Quản lý căn → card share → tick/selection → Tiếp → client → review → Gửi cho khách (5 taps from the board flow; the owner-approved count is recorded here).
- Path B, client first: Quản lý khách → client → Gửi căn → Chọn 3 căn hợp nhất → Xem lại → Gửi cho khách (6 taps from the hub).
- No-client send: from the board, card share → Tiếp → Gửi không chọn khách (3 taps from the board, 4 from the hub); it skips review.

The main action is the app-drawn actionbar button. There is no tab bar or FAB.

Routes: choose-client is `/v2/send/clients`; review is `/v2/send/review`. Neither route accepts a startapp code. Direct entry without selected listings returns to `/v2/listings`.
