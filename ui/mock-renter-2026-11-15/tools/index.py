"""Dung index.html (trang tong) tu thu muc shots/. Chay: python tools/index.py"""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
S = [
    ('request', '/request/:id · Yêu cầu của tôi', 'Nhu cầu hiện tại của tôi là gì và còn sửa được mấy lần?', 'Lưu thay đổi', '1 (nếu dòng hub mở /request; hiện hub mở bot) · 2 qua Kho › Sửa', ['request-light', 'request-dark', 'request-empty-light'], 'Thẻ tóm tắt có dải ngân sách lớn, 3 ô số liệu, nhãn khu vực và thanh còn bao nhiêu lượt sửa; dưới là form chip, ô đã đổi viền nổi bật.'),
    ('profile', '/me/profile · Hồ sơ thuê', 'Hồ sơ của tôi đang lưu những gì?', 'Xoá hồ sơ của tôi (nút nguy hiểm)', '2 (Hub › Riêng tư › Hồ sơ)', ['profile-light', 'profile-dark', 'profile-empty-light'], 'Avatar chữ cái đầu, dải ngân sách, lưới 6 ô số liệu có icon, nhóm Hoạt động có icon nền màu.'),
    ('privacy', '/me/privacy · Riêng tư', 'Căn nào tôi đã giữ và ai thấy gì của tôi?', 'Giữ danh sách / Không giữ (trong thẻ)', '1', ['privacy-light', 'privacy-dark', 'privacy-empty-light'], 'Thẻ căn đã giữ với 3 ảnh kèm giá và hạn lưu; nhóm Riêng tư có chip đếm, dòng khoá trấn an.'),
    ('history', '/history/:id · Lịch sử buổi xem', 'Tôi đã xem những căn nào và thấy sao?', 'không có (màn tra cứu)', '2', ['history-light', 'history-dark', 'history-empty-light'], '3 ô số lớn (đã xem, ưng, có thể chốt) rồi danh sách có ảnh, giá, nhãn phản hồi màu và ghi chú.'),
    ('kept', '/kept/:id · Căn đã giữ', 'Những căn tôi đã ưng, còn trống hay đã thuê?', 'Giữ danh sách / Không giữ (nút đáy)', '2 nếu thẻ Căn đã giữ ở Riêng tư mở màn này; đường hiện có là Hồ sơ › Đã giữ = 3', ['kept-light', 'kept-dark', 'kept-empty-light'], 'Căn ưng nhất là thẻ ảnh lớn có giá đè lên ảnh và lưới thông số; các căn còn lại là dòng ảnh, căn đã thuê xám đi.'),
    ('contacts', '/contacts/:id · Ai có số của bạn', 'Những môi giới nào đang có số của tôi?', 'không có (màn tra cứu)', '2', ['contacts-light', 'contacts-dark', 'contacts-empty-light'], 'Số lớn "4 môi giới", thẻ số điện thoại của tôi, mỗi dòng avatar màu, nhãn trạng thái và ảnh các căn.'),
    ('debrief', '/debrief/:id · Phản hồi sau buổi xem', 'Căn vừa xem thế nào? (1 chạm)', '4 ô trả lời 1 chạm', '1 (dòng Hôm nay hoặc tin bot)', ['debrief-light', 'debrief-dark', 'debrief-empty-light', 'debrief-tags-light', 'debrief-tags-dark', 'debrief-done-light', 'debrief-done-dark'], 'Thẻ ảnh căn vừa xem, rồi bốn ô lớn màu Ưng / Không ưng / Có thể chốt / Không xem được. Hai bước sau: điểm cộng-trừ; tóm tắt.'),
    ('kho', '/kho/:id · Kho căn', 'Có những căn nào khớp yêu cầu để xin xem?', 'Xin xem N căn', '1', ['kho-light', 'kho-dark', 'kho-empty-light', 'kho-grid-light', 'kho-grid-dark'], 'Dòng ảnh lớn, giá Space Grotesk, nhãn vị trí giá, vòng tích chọn; có dạng lưới 2 cột.'),
]


def main():
    out = ['<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Mẫu khách thuê 15/11</title>',
           '<link rel="stylesheet" href="../mock-renter-2026-11-08/_base/tokens.css"><link rel="stylesheet" href="../mock-renter-2026-11-08/_base/fonts.css">',
           '<style>body{margin:0;background:var(--c-bg);color:var(--c-text);font:var(--t-body);padding:24px}h1{font:var(--t-h1)}h2{font:var(--t-h2);margin:0}'
           '.s{margin:28px 0;padding:16px;background:var(--c-surface);border-radius:20px;box-shadow:var(--sh-card)}.s p{margin:4px 0;color:var(--c-muted)}'
           '.s b{color:var(--c-text)}.row{display:flex;gap:16px;overflow-x:auto;padding:12px 0}.row figure{margin:0;flex:none}'
           '.row img{width:260px;border-radius:16px;border:1px solid var(--c-border);display:block}.row figcaption{font:var(--t-mono-sm);color:var(--c-muted);margin-top:4px}'
           'a{color:var(--c-accent-text)}</style></head><body>',
           '<h1>Mẫu giao diện khách thuê, hướng B (15/11/2026)</h1><p>8 màn chưa có mẫu. Khung 390px, sáng + tối + trạng thái rỗng. Màn /pick/:id không vẽ: đó là màn của môi giới (xem README). '
           'Dùng nền chung của mẫu 08/11 (<a href="../mock-renter-2026-11-08/index.html">mock-renter-2026-11-08</a>).</p>']
    for slug, title, q, act, taps, shots, desc in S:
        out.append('<div class="s"><h2>%s</h2><p><b>Câu hỏi chính:</b> %s</p><p><b>Hành động chính:</b> %s · <b>Chạm từ trang chính:</b> %s</p><p>%s</p><p><a href="%s.html?lang=vi">mở HTML</a></p><div class="row">'
                   % (title, q, act, taps, desc, slug))
        for s in shots:
            out.append('<figure><img src="shots/%s.png" alt="%s"><figcaption>%s</figcaption></figure>' % (s, s, s))
        out.append('</div></div>')
    out.append('</body></html>')
    (ROOT / 'index.html').write_text(''.join(out), encoding='utf-8')
    print('index ok')


main()
