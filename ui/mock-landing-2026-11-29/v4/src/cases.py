from rec import *

FULLPOST = ("Cho thuê căn hộ 2PN view biển Sơn Trà, 65m2, full nội thất, 2 WC, cho nuôi thú cưng, "
            "trống ngay, cọc 1 tháng, thuê tối thiểu 6 tháng. Giá 12tr/tháng. LH 0901234567")
SAVE = "✅ Đúng rồi, lưu tin"

@case("c01", "Forward 1 tin đủ thông tin + ảnh (đăng thẳng)", "Môi giới forward một bài từ kênh cho thuê kèm 1 ảnh; bot tóm tắt, môi giới bấm lưu.")
def c01():
    r = Rec()
    r.fwdphoto(FULLPOST, "p1")
    r.tap(SAVE)
    return r

@case("c02", "Forward thiếu giá, bot hỏi giá, gõ 13tr", "Bài không có giá; bot hỏi giá; môi giới gõ 13tr.")
def c02():
    r = Rec()
    r.fwdphoto("Cho thuê căn hộ 2PN Sơn Trà, 65m2, full nội thất, 2 WC, trống ngay. LH 0901234567", "p1")
    r.say("13tr")
    r.tap(SAVE)
    return r

@case("c03", "Thiếu quận, bot đưa nút chọn quận", "Bài không ghi quận/đường; bot hỏi khu vực bằng nút.")
def c03():
    r = Rec()
    r.fwdphoto("Cho thuê căn hộ 2PN, 65m2, full nội thất, 2 WC, cho nuôi thú cưng, trống ngay, cọc 1 tháng, thuê tối thiểu 6 tháng. Giá 12tr/tháng. LH 0901234567", "p1")
    r.tap(SAVE)
    r.tap("Sơn Trà")
    return r

@case("c04", "Dán bài (không forward) rồi gửi ảnh", "Môi giới gõ/dán bài, gửi ảnh, bot xử lý sau 5 giây gom.")
def c04():
    r = Rec()
    r.say(FULLPOST)
    r.photo("p1")
    r.flush()
    r.tap(SAVE)
    return r

@case("c05", "Ảnh lạc gửi riêng sau tin (ảnh muộn ghép bài)", "Môi giới forward chữ trước, vài giây sau ảnh tới riêng; bot ghép ảnh vào bài đang giữ.")
def c05():
    r = Rec()
    r.fwd(FULLPOST)
    r.photo("late-1")
    r.flush()
    return r

@case("c06", "Forward lại căn đã có (trùng căn)", "Căn đã lưu; môi giới forward lại đúng bài đó kèm ảnh khác; bot hỏi cập nhật căn cũ hay giữ.")
def c06():
    r = Rec()
    r.fwdphoto(FULLPOST, "first", mid=1)
    r.tap(SAVE)
    r.fwdphoto(FULLPOST, "second", mid=2)
    r.tap_like("Cập nhật căn cũ")
    return r

@case("c07", "Tin không phải cho thuê / lạc đề", "Môi giới gửi câu chuyện phiếm và forward một tin bán nhà; bot xử lý thế nào.")
def c07():
    r = Rec()
    r.say("Hôm nay trời đẹp quá, đi cà phê không?")
    r.fwd("Bán nhà mặt tiền đường Nguyễn Văn Linh 5 tầng, giá 18 tỷ, sổ hồng chính chủ. LH 0905555666")
    r.fwd("Tuyển nhân viên sale bất động sản lương 15tr + hoa hồng. Gửi CV qua zalo 0905555666")
    return r

@case("c08", "Thêm khách bằng bài cầu thuê", "Môi giới dán bài khách cần thuê; bot tóm tắt yêu cầu; bấm lưu.")
def c08():
    r = Rec()
    r.cmd("clients")
    r.tap("Thêm thao tác")
    r.tap("Thêm khách")
    r.tap_data("clients:addmode:paste")
    r.say("Khách Lan, 2 phòng ngủ, Sơn Trà, ngân sách 13 triệu, dọn vào 01/12, có nuôi mèo, liên hệ 0901234567")
    r.tap_data("clients:pasteok")
    r.tap("➡️ Bỏ qua, tìm luôn")
    return r


def _env(r):
    from scripts.e2e.scenarios.r import Env
    e = Env(r.sim); e.__enter__(); r.closers.append(lambda: e.__exit__(None, None, None)); r.env = e
    return e

def _make_client(r, text=None):
    d = r.sim.seed["district"]
    r.cmd("clients")
    r.tap("Thêm thao tác"); r.tap("Thêm khách"); r.tap_data("clients:addmode:paste")
    r.say(text or f"Khách Lan, 2 phòng ngủ, {d}, ngân sách 13 triệu, dọn vào 01/12, liên hệ 0901234567")
    r.tap_data("clients:pasteok")
    r.tap("➡️ Bỏ qua, tìm luôn")

@case("c09", "Gửi căn cho khách (chọn căn, ngôn ngữ, gửi)", "Có khách và 3 căn; môi giới chọn căn gửi cho khách, bot soạn tin kèm link trang khách.")
def c09():
    r = Rec(uid=880001, tier=None)
    _env(r)
    _make_client(r)
    r.tap("Gửi 1")
    return r


@case("c10", "Lịch xem: khách đặt, môi giới chốt giờ", "Môi giới gửi căn; khách mở link đặt buổi chiều; bot báo môi giới; môi giới bấm giờ chốt.")
def c10():
    import re
    r = Rec(uid=880001, tier=None)
    e = _env(r)
    _make_client(r)
    r.tap("1. Gửi cho khách")
    r.tap_like("Xong, tạo tin nhắn")
    link = re.search(r"/s/([A-Za-z0-9_-]+)", r.events[-1]["text"])
    r.tap("✅ Đã gửi cho khách")
    token = link.group(1)
    import db
    lids = [x for x in db.get_share_page(token, bump_view=False)["listing_ids"]] if hasattr(db, "get_share_page") else None
    lid = lids[0] if lids else None
    r.note("Khách mở link trang riêng và đặt lịch xem buổi chiều 27/10 (thao tác trên web, không phải chat)")
    st, body = e.pubj(f"/s/{token}/book", {"listing_id": lid, "name": "Khách Lan", "phone": "0911222333",
                                             "preferred_date": "2026-10-27", "band": "afternoon", "note": ""})
    e.drain(); r._collect()
    r.tap_like("14")
    return r


@case("c11", "Các lệnh menu", "Môi giới gõ lần lượt /menu /clients /viewings /premium /thongbao /help.")
def c11():
    r = Rec(uid=880001, tier=None)
    for c in ("menu", "clients", "viewings", "premium", "thongbao", "help"):
        r.cmd(c)
    return r

@case("c12", "/start người mới chưa đăng ký", "Người lạ lần đầu mở bot.")
def c12():
    r = Rec(uid=990123, tier=None)
    r.cmd("start")
    r.tap("Anh")
    return r

@case("c13", "Lỗi: giá không đọc được, ảnh quá số lượng", "Trả lời giá bằng chữ vô nghĩa; gửi album quá nhiều ảnh.")
def c13():
    r = Rec()
    r.fwdphoto("Cho thuê căn hộ 2PN Sơn Trà, 65m2, full nội thất, 2 WC, trống ngay. LH 0901234567", "p1")
    r.say("giá ngon lắm")
    r.say("-5 triệu")
    r.album(22, "Cho thuê căn hộ 2PN Sơn Trà, giá 12tr, full nội thất, LH 0901234567")
    return r


# ---- 11/11 sau CHATFIX / PRICEMSG / DUTDIEM / FOREIGNTXT --------------------------------------
@case("c14", "Bấm lưu khi thiếu giá, bot hỏi giá, gõ 13tr (PRICEMSG)", "Bài thiếu giá và vài trường khác; môi giới bấm lưu, bot hỏi giá, môi giới gõ 13tr: câu nhận giá và phần còn thiếu chung một tin.")
def c14():
    r = Rec()
    r.fwdphoto("Cho thuê căn hộ 2PN Sơn Trà, 65m2, full nội thất, 2 WC, trống ngay. LH 0901234567", "p1")
    r.tap(SAVE)
    r.say("13tr")
    return r

@case("c15", "Chỉ thiếu giá: gõ giá là lưu xong (PRICEMSG)", "Bài đủ mọi thứ trừ giá; bấm lưu, bot hỏi giá, gõ 13tr: một tin 'đã nhận giá, căn đã lưu'.")
def c15():
    r = Rec()
    r.fwdphoto(FULLPOST.replace(" Giá 12tr/tháng.", ""), "p1")
    r.tap(SAVE)
    r.say("13tr")
    return r

@case("c16", "Tin cho thuê có chữ 'khuyến mãi' / 'việc làm' (DUTDIEM)", "Hai bài cho thuê thật có chữ quảng cáo; trước đây bị chặn là tin rác, nay được nhận. Kèm một tin tuyển dụng gõ tay: câu riêng, có nút Trang chính.")
def c16():
    r = Rec()
    r.fwdphoto("Cho thuê căn studio full nội thất đường Võ Nguyên Giáp, Sơn Trà, 35m2. Giá 7tr/tháng, khuyến mãi còn 5tr tháng đầu. LH 0901234567", "p1")
    r.fwdphoto("Cho thuê căn hộ 2PN Hải Châu 10tr/tháng, 70m2, full nội thất, gần trung tâm giới thiệu việc làm, tiện đi lại. LH 0901234567", "p2", mid=8)
    r.say("Công ty BĐS cần tuyển gấp 5 chuyên viên tư vấn, thu nhập 20-30 triệu/tháng, nộp hồ sơ qua email hr@abc.vn")
    return r

@case("c17", "Tin chữ tiếng Nga / Trung / Hàn (FOREIGNTXT) + câu lạc đề", "Ba bài cho thuê chỉ có chữ bằng ngoại ngữ, trước đây bị từ chối 'chưa đủ dấu hiệu bất động sản'; cuối cùng một câu chuyện phiếm để xem câu nhắc trỏ đúng nút ☰ Trang chính.")
def c17():
    r = Rec()
    r.fwd("Студия на улице Phan Tu, 8 млн/мес, депозит 1 месяц, есть стиральная машина.")
    r.fwd("五行山郡 An Thuong 区 一室一厅公寓 每月800万越南盾 包水电网", mid=9)
    r.fwd("다낭 미케비치 근처 Ho Nghinh 거리 2베드룸 월 1,400만동, 보증금 1개월", mid=10)
    r.say("Hôm nay trời đẹp quá, đi cà phê không?")
    return r


@case("c09b", "Đăng tìm liên môi giới", "Từ kết quả khớp, bấm Đăng tìm liên môi giới rồi xác nhận.")
def c09b():
    r = Rec(uid=880001, tier=None)
    _env(r)
    _make_client(r)
    r.tap("📣 Đăng tìm liên môi giới")
    r.tap("📣 Đăng tìm")
    return r
