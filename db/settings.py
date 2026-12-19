"""Admin-editable settings (ADMINCFG, spec .coord/admincfg/spec.md).

Order of truth for ``get``: a valid row in the ``settings`` table > an environment variable of the same name >
(a legacy module constant that someone changed away from the default, e.g. a test patching ``config.X``) >
the default written in ``REGISTRY``. The table is cached for ``CACHE_SECONDS`` per database path; the
bot and the webapp are two processes with no change channel, so a change made in one shows in the other within
that window and needs no restart. Secrets are never in the registry.
"""
from __future__ import annotations

import json
import logging
import os
import re
import sys
import time
from contextlib import closing
from dataclasses import dataclass

from core import config
from .core import connect, _now
from .broker_terms import FEETOGGLE_TEXT
from . import paysafe_text

log = logging.getLogger(__name__)

CACHE_SECONDS = 2.0
_clock = time.monotonic          # tests replace this to step past the cache without sleeping

_TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


class SettingError(Exception):
    """A refused read or write. ``code`` is one of unknown_key, not_editable, not_admin, bad_type, out_of_range."""

    def __init__(self, code, key="", text_vi=""):
        super().__init__(f"{code}: {key}")
        self.code, self.key = code, key
        self.text_vi = text_vi or _TEXT_VI.get(code, "Không lưu được cài đặt.")


_TEXT_VI = {
    "unknown_key": "Cài đặt này không tồn tại.",
    "not_editable": "Cài đặt này không sửa được từ đây (nằm trong tệp .env).",
    "not_admin": "Chỉ quản trị mới đổi được cấu hình.",
    "bad_type": "Giá trị không đúng dạng của cài đặt này.",
    "out_of_range": "Giá trị nằm ngoài khoảng cho phép.",
    "bad_request": "Yêu cầu không hợp lệ.",
}


@dataclass(frozen=True)
class Spec:
    type: str                      # bool | int | float | text | time
    default: object
    group: str                     # broker | renter | money | system
    label_vi: str
    help_vi: str = ""
    unit_vi: str = ""
    min: float | None = None
    max: float | None = None
    max_len: int = 200
    money: bool = False
    storage: str = "settings"      # "pilot_mode" = the old table stays the source of truth
    scale: int = 1                 # the page shows value * scale (the fee rate 0.30 is shown as 30 %)
    env_one_only: bool = False     # the old code accepted only "1" as on (REPLY_AI): "true" in env stays off
    legacy: tuple | None = None    # (module, attr[, dict key[, divisor]]) read as "env" when it differs from default

    @property
    def label(self):
        """Short alias of ``label_vi`` (PAYSAFE test reads ``REGISTRY[key].label``)."""
        return self.label_vi


def _s(type_, default, group, label, help_="", unit="", lo=None, hi=None, **kw):
    return Spec(type_, default, group, label, help_, unit, lo, hi, **kw)


REGISTRY: dict[str, Spec] = {
    "RENTER_CONSENT_ENABLED": _s("bool", False, "renter", "Yêu cầu người thuê đồng ý",
                                  "Khi bật, người thuê phải đồng ý trước khi gửi dữ liệu."),
    "CONSENT_GATE_ENABLED": _s("bool", False, "system", "Yêu cầu môi giới đồng ý điều khoản",
                                "Khi bật, môi giới phải đồng ý với Điều khoản và Chính sách quyền riêng tư."),
    "SHARE_FRESH_MAX_DAYS": _s("int", 7, "broker", "Gia hạn độ mới của tin khi gửi khách",
                               "Khi môi giới gửi căn cho khách, tin đăng được coi là mới thêm tối đa số ngày này (0 = tắt).",
                               "ngày", 0, 14),
    # --- Tiền & gói ---
    "TRUENEST_FEE_ENABLED": _s("bool", False, "money", "Thu phí giới thiệu khách TrueNest",
                               FEETOGGLE_TEXT["fee_help_vi"],
                               money=True),
    "TRUENEST_FEE_RATE": _s("float", 0.25, "money", "Phí khách TrueNest",
                            "Tỷ lệ phần trăm hoa hồng TrueNest thu đối với giao dịch từ khách do TrueNest giới thiệu.",
                            "%", 0, 0.5, money=True, scale=100),
    "TRUENEST_FEE_FLOOR_VND": _s("int", 1_000_000, "money", "Phí giới thiệu tối thiểu",
                                 "Sàn của phí giới thiệu tính theo tiền nhà (không bao giờ quá 25% tiền nhà). "
                                 "Không dùng từ 13/12: phí tính theo số tháng thuê.",
                                 "₫", 0, 5_000_000, money=True),
    "TRUENEST_FEE_CAP_VND": _s("int", 0, "money", "Phí giới thiệu tối đa",   # FEEMONTH 13/12: Khanh bỏ trần 30 tr
                               "Mức phí giới thiệu tối đa khi tính theo giá thuê (0 = không giới hạn).",
                               "₫", 0, 200_000_000, money=True),
    "TRUENEST_FEE_ON_RENT": _s("bool", False, "money", "Tính phí theo tiền nhà",
                               "Khi bật, phí giới thiệu của giao dịch mới được tính theo giá thuê một tháng (thay vì theo hoa hồng).",
                               money=True),
    "TRUENEST_FEE_SHORT_LEASE_MONTHS": _s("int", 6, "money", "Giảm một nửa phí cho hợp đồng dưới N tháng",
                                          "Hợp đồng có thời hạn thuê dưới số tháng này được giảm một nửa phí giới thiệu. Không sử dụng từ 13/12: phí tính theo số tháng thuê.",
                                          "tháng", 1, 24, money=True),
    "TRUENEST_FEE_ROUND_VND": _s("int", 100_000, "money", "Bội số làm tròn phí",
                                 "Phí giới thiệu tính theo giá thuê được làm tròn đến bội số này.",
                                 "₫", 1_000, 1_000_000, money=True),
    "TRUENEST_FEE_MAX_SHARE": _s("float", 0.25, "money", "Phí tối thiểu không quá (% tiền nhà)",
                                 "Phí giới thiệu (kể cả khi làm tròn) không vượt phần trăm này của một tháng tiền nhà.",
                                 "%", 0.05, 1, money=True, scale=100),
    "TRUENEST_FEE_WINDOW_DAYS": _s("int", 90, "money", "Thời hạn tính phí giới thiệu khách TrueNest",
                                   "Số ngày kể từ khi TrueNest giới thiệu khách mà giao dịch vẫn thuộc diện tính phí.",
                                   "ngày", 1, 365, money=True),
    "PAYMENT_BANK": _s("text", "", "money", "Ngân hàng nhận phí",
                       "Thông tin tài khoản ngân hàng hiển thị cho môi giới khi chuyển khoản thanh toán phí.", "", money=True,
                       legacy=("core.config", "PAYMENT_BANK")),
    "PAYMENT_MOMO": _s("text", "", "money", "MoMo nhận phí",
                       "Số MoMo hiển thị cho môi giới khi thanh toán phí.", "", money=True,
                       legacy=("core.config", "PAYMENT_MOMO")),
    "PILOT_MODE": _s("bool", False, "money", "Chế độ dùng thử",
                     FEETOGGLE_TEXT["pilot_help_vi"],
                     money=True, storage="pilot_mode"),
    # PAYSAFE (04/12): on = bot + mini app hide Premium price/transfer; /premium web page stays open. Read only via
    # db.gate.payment_safe_mode(). Fallback: env PAYMENT_SAFE_MODE=1 + restart.
    "PAYMENT_SAFE_MODE": _s("bool", False, "money", paysafe_text.ADMIN_LABEL_VI, paysafe_text.ADMIN_HELP_VI,
                            money=True),
    "SPONSOR_ENABLED": _s("bool", False, "money", "Căn tài trợ",
                           "Khi bật, môi giới có thể gửi căn tài trợ cho khách đã đồng ý nhận; khi tắt, mục tài trợ sẽ bị ẩn và không trừ credit của căn chưa được mở.", money=True),
    "SPONSOR_PRICE_VND": _s("int", 5_000, "money", "Giá căn tài trợ", "", "₫", 1_000, 1_000_000,
                             money=True),
    "SPONSOR_MIN_TOPUP_VND": _s("int", 50_000, "money", "Nạp tối thiểu", "", "₫", 10_000, 10_000_000,
                                 money=True),
    "PREMIUM_PRICE_VND": _s("int", 149_000, "money", "Giá Premium",
                            "Giá gói Premium trong một tháng.",
                            "₫/tháng", 10_000, 5_000_000, money=True),
    "PERSONAL_TRIAL_DAYS": _s("int", 14, "money", "Thời gian dùng thử Premium",
                              "Số ngày dùng thử Premium của mỗi môi giới (một lần).", "ngày", 0, 90,
                              legacy=("db.gate", "PERSONAL_TRIAL_DAYS")),
    "BRIDGE_GRACE_DAYS": _s("int", 30, "money", "Thời gian miễn phí chuyển tiếp Zalo/WhatsApp",
                             "Số ngày miễn phí cho môi giới đã nối cầu khi tính năng chuyển sang Premium.",
                             "ngày", 0, 90, money=True),
    # LEADFIRST (Khanh 05/12): quyền Premium «Được báo khách mới trước (vài giây)».
    "LEAD_PRIORITY_DELAY_SECONDS": _s("int", 5, "money", "Thời gian ưu tiên báo khách mới cho Premium",
                                      "Khi khách mới phù hợp với nhiều môi giới và có môi giới dùng gói Premium, môi giới dùng gói Miễn phí nhận thông báo muộn hơn số giây này (0 = tắt).", "giây", 0, 60, money=True),
    # --- Môi giới ---
    "BROADCAST_DAILY_LIMIT": _s("int", 3, "broker", "Giới hạn gửi yêu cầu vào nhóm mỗi ngày",
                                "Số lần một môi giới được gửi yêu cầu vào nhóm môi giới trong 24 giờ.", "lần/ngày", 0, 100,
                                legacy=("core.config", "BROADCAST_DAILY_LIMIT")),
    "BROADCAST_WEEKLY_LIMIT": _s("int", 10, "broker", "Giới hạn gửi yêu cầu vào nhóm mỗi tuần",
                                 "Số lần gửi yêu cầu vào nhóm môi giới trong 7 ngày.", "lần/tuần", 0, 500,
                                 legacy=("core.config", "BROADCAST_WEEKLY_LIMIT")),
    "BROADCAST_COOLDOWN_HOURS": _s("int", 6, "broker", "Khoảng cách giữa hai lần gửi yêu cầu vào nhóm",
                                   "Số giờ tối thiểu giữa hai lần gửi yêu cầu vào nhóm môi giới.", "giờ", 0, 168,
                                   legacy=("core.config", "BROADCAST_COOLDOWN_HOURS")),
    "LISTING_RATE_FREE_PER_HOUR": _s("int", 10, "broker", "Tin đăng mỗi giờ · Miễn phí",
                                     "Số tin một môi giới dùng gói Miễn phí được đăng trong một giờ.", "tin/giờ", 1, 500,
                                     legacy=("core.config", "RATE_LIMITS_PER_HOUR", "free")),
    "LISTING_RATE_PREMIUM_PER_HOUR": _s("int", 30, "broker", "Tin đăng mỗi giờ · Premium",
                                        "Số tin một môi giới dùng gói Premium được đăng trong một giờ.", "tin/giờ", 1, 500,
                                        legacy=("core.config", "RATE_LIMITS_PER_HOUR", "premium")),
    "OFFTOPIC_STRIKE_REPEAT": _s("int", 5, "broker", "Ngưỡng tin lạc đề tính một vi phạm",
                                 "Số tin không liên quan đến cho thuê nhà trong 60 phút để tính một vi phạm.",
                                 "tin", 2, 50),
    "PHOTO_DAILY_CAP": _s("int", 500, "broker", "Ảnh tối đa mỗi ngày",
                          "Số ảnh một môi giới được gửi mỗi ngày theo giờ Việt Nam (dùng chung cho bot và Mini App).",
                          "ảnh/ngày", 20, 5000),
    "SEND_MAX_LISTINGS": _s("int", 5, "broker", "Số căn tối đa mỗi lần gửi khách",
                            "Số căn tối đa trong một lần gửi cho khách.", "căn", 1, 20,
                            legacy=("db.send_rules", "SEND_MAX_LISTINGS")),
    "REMIND_DAILY_CAP": _s("int", 3, "broker", "Số tin nhắc việc tối đa mỗi ngày",
                           "Số tin nhắc việc tổng hợp tối đa gửi cho một môi giới trong một ngày.", "tin/ngày", 0, 20,
                           legacy=("db.remind_budget", "DAILY_CAP")),
    # --- Khách thuê ---
    "RENTER_QUIET_START": _s("time", "23:00", "renter", "Giờ yên lặng bắt đầu",
                             "Từ giờ này bot khách thuê không nhắn (giờ Việt Nam).", ""),
    "RENTER_QUIET_END": _s("time", "06:00", "renter", "Giờ yên lặng kết thúc",
                           "Tới giờ này bot khách thuê mới nhắn lại (giờ Việt Nam).", ""),
    # KHOINVITE 09/12 (Khanh «Đầu gửi ngay, sau cách 30 phút»): 15 -> 1 phút, 180 -> 30 phút. Nhãn và mô tả đúng với code:
    # đếm từ ĐỀ XUẤT ĐẦU TIÊN của môi giới (renter_notify.plan), không phải từ lúc khách gửi yêu cầu. Chữ đã duyệt 09/12.
    "RENTER_FIRST_NOTICE_MINUTES": _s("int", 1, "renter", "Thời gian chờ thông báo đề xuất đầu tiên",
                                      "Khoảng thời gian từ khi có đề xuất đầu tiên đến khi bot thông báo cho khách.", "phút", 0, 1440),
    "RENTER_NOTICE_GAP_MINUTES": _s("int", 30, "renter", "Khoảng cách giữa hai thông báo đề xuất căn",
                                    "Khoảng thời gian tối thiểu giữa hai thông báo đề xuất căn cho cùng một khách.", "phút", 10, 1440),
    # KHOOFF 14/12 (Khanh): default OFF (was True) until Ember is open to renters on their own; admin turns it on in Quản trị.
    # KHOINVITE (Khanh 09/12 «1 nút ẩn hiện trang kho», phạm vi «ẩn hết phía khách»). Chữ đã duyệt 09/12.
    "RENTER_STOCK_ENABLED": _s("bool", False, "renter", "Hiển thị kho căn cho khách thuê",
                               "Khi tắt, hệ thống ẩn kho trong Mini App khách thuê, tin nhắn gợi ý xem kho, trang công khai /kho và lối vào từ nút Telegram. Phía môi giới không thay đổi. Khi bật lại, quy tắc 30 phút / 1 ngày tiếp tục được áp dụng."),
    # KHOINVITE (Khanh 09/12): the bot suggests the TrueNest stock once per request, and the mini app shows the stock
    # from that moment. Milestone 1 = this key (was 120 minutes, "no home yet"); milestone 2 = the two keys below.
    "RENTER_NO_OFFER_INVITE_MINUTES": _s("int", 30, "renter", "Mốc 1: thời gian chờ gợi ý xem kho",
                                         "Khoảng thời gian kể từ khi khách tạo yêu cầu mà vẫn chưa đủ số đề xuất, trước khi bot gợi ý khách xem kho (đồng thời mở kho trong Mini App).", "phút", 10, 10080),
    "RENTER_STOCK_INVITE_MIN_OFFERS": _s("int", 3, "renter", "Mốc 1: số đề xuất tối thiểu",
                                         "Nếu số căn được đề xuất đạt ngưỡng này trở lên, bot không gợi ý xem kho ở mốc 1 mà chờ mốc 2.", "căn", 1, 50),
    "RENTER_STOCK_INVITE_LATE_HOURS": _s("int", 24, "renter", "Mốc 2: thời gian chờ khi chưa xác nhận lịch xem",
                                         "Khoảng thời gian kể từ khi khách tạo yêu cầu, nếu đã đủ đề xuất nhưng vẫn chưa chốt được lịch xem nào, trước khi bot gợi ý xem kho.", "giờ", 1, 720),
    # OFFERBAL (Khanh 07/12): TrueNest finds more agents by itself when a renter still has few homes.
    "AUTO_MORE_MINUTES": _s("int", 120, "renter", "Thời gian chờ tự động mời thêm môi giới",
                            "Khoảng thời gian từ thông báo đầu tiên gửi đến môi giới (hoặc lần khách bấm Yêu cầu thêm) mà khách vẫn còn ít căn, trước khi TrueNest tự động mời thêm môi giới.", "phút", 30, 1440),
    "AUTO_MORE_MIN_HOMES": _s("int", 5, "renter", "Số căn tối thiểu để không mời thêm môi giới",
                              "Nếu khách có ít hơn số căn này, TrueNest tự động mời thêm môi giới.", "căn", 1, 50),
    "AUTO_MORE_MAX_ROUNDS": _s("int", 3, "renter", "Số lần tự động mời thêm môi giới tối đa",
                               "Số lần TrueNest tự động mời thêm môi giới cho một yêu cầu.", "lần", 0, 10),
    "RENTER_REQUEST_DAYS": _s("int", 7, "renter", "Thời hạn hiệu lực của yêu cầu",
                              "Số ngày một yêu cầu của khách còn hiệu lực.", "ngày", 1, 60),
    "RENTER_REQUESTS_PER_WEEK": _s("int", 3, "renter", "Số yêu cầu mới mỗi tuần",
                                   "Số yêu cầu mới một khách được gửi trong 7 ngày.", "yêu cầu", 1, 20),
    "RENTER_EDITS_MAX": _s("int", 3, "renter", "Số lần chỉnh sửa yêu cầu",
                           "Số lần khách được sửa một yêu cầu.", "lần", 0, 20),
    # RENTERGATE (Khanh 05/12): who may use the renter bot + renter mini app during the broker trial. Read only via
    # core.renter_gate. The admin and the test accounts always pass; /s/ and /m/ pages are never gated.
    "RENTERGATE_MODE": _s("int", 1, "renter", "Phạm vi khách thuê được sử dụng bot",
                          "1 = chỉ khách đến qua link môi giới gửi; 2 = thêm thành viên nhóm Telegram khách thử "
                          "nghiệm; 3 = mở cho mọi khách. Quản trị và tài khoản thử luôn dùng được. Trang /s/, /m/ "
                          "và /kho không bị chặn.", "chế độ", 1, 3),
    "RENTERGATE_CHAT_ID": _s("text", "", "renter", "Mã nhóm khách thử nghiệm",
                             "Mã nhóm Telegram (số âm, ví dụ -100…) dùng ở chế độ 2. Bot khách thuê phải có mặt trong nhóm.",
                             max_len=32),
    # SHAREENTRY (Khanh 09/12): new renters one broker may bring into the renter bot from his /s/ pages per rolling 24 h.
    # TERMS8 (Điều 8.5): over the cap the renter still enters and creates a request; only the source is not written.
    # The default 20 is a proposal (not yet approved); label and help are working text (chờ duyệt).
    "SHARE_START_DAILY_CAP": _s("int", 20, "renter", "Yêu cầu được báo trước qua trang /s/ mỗi ngày",
                                "Mỗi môi giới, trong 24 giờ, được báo trước tối đa bấy nhiêu yêu cầu mới từ khách vào "
                                "bot qua trang /s/ của mình. Quá số này, khách vẫn vào bot và tạo yêu cầu, nhưng môi "
                                "giới đó không được báo trước. Số này hiện trong Điều khoản (điều 8.5). Chữ chờ duyệt.",
                                "yêu cầu", 1, 500),
    "LEAD_BROKERS_PER_ROUND": _s("int", 5, "renter", "Số môi giới được mời mỗi vòng",
                                 "Số môi giới được mời trả lời một yêu cầu trong mỗi vòng.", "môi giới", 1, 20,
                                 legacy=("db.lead_priority", "BROKERS_PER_ROUND")),
    "LEAD_PRIORITY_MIN_QUALITY": _s("int", 50, "renter", "Điểm chất lượng tin tối thiểu để được ưu tiên",
                                    "Tin đăng phải đạt điểm này mới được ưu tiên giữ chỗ.", "điểm", 0, 100,
                                    legacy=("db.lead_priority", "PRIORITY_MIN_QUALITY")),
    "LEAD_PRIORITY_WINDOW_MINUTES": _s("int", 30, "renter", "Thời gian ưu tiên",
                                       "Khoảng thời gian môi giới có tin chất lượng tốt được ưu tiên trả lời trước.", "phút", 0, 240,
                                       legacy=("db.lead_priority", "PRIORITY_WINDOW_SECONDS", None, 60)),
    # --- Hệ thống ---
    "TRANSLATION_ENABLED": _s("bool", True, "system", "Dịch AI bài đăng",
                              "Khi bật, AI dịch bài đăng sang các ngôn ngữ khác.",
                              legacy=("core.config", "TRANSLATION_ENABLED")),
    "LISTING_AI": _s("bool", True, "system", "AI đọc bài môi giới dán",
                     "Khi bật, AI đọc nội dung tin môi giới dán. Khi tắt, hệ thống chỉ dùng bộ phân tích theo quy tắc."),
    "DESC_AI": _s("bool", False, "system", "AI viết mô tả căn",
                  "Khi bật, AI viết 1–3 câu mô tả từ tin gốc nếu căn chưa có mô tả."),
    "AI_BROKER_DAILY_CAP": _s("int", 100, "system", "Lượt AI mỗi môi giới mỗi ngày",
                              "Trần số lần gọi AI (đọc tin, mô tả, dịch, hiểu câu ngắn) cho mỗi môi giới, theo ngày Việt Nam.",
                              "lượt/ngày", 0, 100_000),
    "AI_RENTER_DAILY_CAP": _s("int", 10, "system", "Giới hạn lượt AI mỗi khách thuê mỗi ngày",
                              "Số lần tối đa bot khách thuê gọi AI để đọc yêu cầu của mỗi khách, tính theo ngày tại Việt Nam.",
                              "lượt/ngày", 0, 100_000),
    "AI_RENTER_DAILY_USD": _s("float", 1.5, "system", "Ngân sách AI chung của khách thuê mỗi ngày",
                              "Tổng chi phí AI của tất cả khách thuê trong mỗi ngày tại Việt Nam (US$). Khi đạt giới hạn, khách sử dụng bộ phân tích theo quy tắc; môi giới không bị ảnh hưởng.",
                              "US$/ngày", 0, 10_000),
    "AI_DAILY_BUDGET_USD": _s("float", 5.0, "system", "Ngân sách AI mỗi ngày",
                               "Tổng chi phí AI trong mỗi ngày tại Việt Nam (US$). Khi đạt giới hạn, AI sẽ tắt cho mọi người đến 0:00.",
                               "US$/ngày", 0, 10_000),
    "AI_SHARE_DAILY_USD": _s("float", 1.0, "system", "Ngân sách dịch link mỗi ngày",
                              "Chi phí AI tối đa để dịch trang giới thiệu căn, tính theo ngày tại Việt Nam.",
                              "US$/ngày", 0, 10_000),
    "AI_NEW_BROKER_DAILY_USD": _s("float", 1.0, "system", "Ngân sách AI tài khoản mới",
                                   "Chi phí tối đa dùng chung cho nhóm môi giới mới, tính theo ngày tại Việt Nam.",
                                   "US$/ngày", 0, 10_000),
    "AI_NEW_BROKER_DAILY_CAP": _s("int", 30, "system", "Lượt AI tài khoản mới",
                                   "Số lượt AI tối đa một môi giới mới được sử dụng trong ngày tại Việt Nam.",
                                   "lượt/ngày", 0, 100_000),
    "REPLY_AI": _s("bool", False, "system", "AI hiểu câu trả lời ngắn",
                   "Khi bật, AI phân tích các câu trả lời ngắn khi bộ xử lý theo quy tắc chưa xác định chắc chắn.", env_one_only=True),
    "REPLY_AI_DAILY_CAP": _s("int", 30, "system", "Lượt AI mỗi môi giới mỗi ngày",
                             "Số lần gọi AI tối đa để hiểu câu trả lời ngắn của mỗi môi giới.", "lượt/ngày", 0, 1000),
    "REPLY_AI_GLOBAL_DAILY_CAP": _s("int", 1500, "system", "Giới hạn lượt AI hiểu câu ngắn toàn hệ thống mỗi ngày",
                                    "Số lần gọi AI tối đa để hiểu câu trả lời ngắn trên toàn hệ thống.", "lượt/ngày", 0, 100_000),
}

# GROUPGATE (Khanh 05/12): only members of one Telegram test group use the broker bot + mini app. Read only via
# core.group_gate. On by default; on with no group id blocks every broker but the admin and the test accounts.
from account import groupgate_text as _gg  # noqa: E402
REGISTRY.update({
    "GROUPGATE_ENABLED": _s("bool", True, "broker", _gg.TEXTS["SET_ENABLED_LABEL"]["vi"],
                            _gg.TEXTS["SET_ENABLED_HELP"]["vi"]),
    "GROUPGATE_CHAT_ID": _s("text", "", "broker", _gg.TEXTS["SET_CHAT_LABEL"]["vi"],
                            _gg.TEXTS["SET_CHAT_HELP"]["vi"], max_len=32),
    "GROUPGATE_INVITE_LINK": _s("text", "", "broker", _gg.TEXTS["SET_LINK_LABEL"]["vi"],
                                _gg.TEXTS["SET_LINK_HELP"]["vi"], max_len=200),
})

# FBSHARE 11/12: share button of the post screen sends the named photos as files (share sheet) and a photo + caption
# to Telegram chats (PreparedInlineMessage). Off by default: "" = nobody, "all" = every broker, else Telegram ids.
REGISTRY.update({
    "POSTSHARE_BROKERS": _s("text", "", "broker", "Chia sẻ bài đăng kèm ảnh",
                            "Để trống = tắt; all = mọi môi giới; hoặc nhập các mã Telegram cách nhau bằng dấu phẩy.", max_len=300),
})

GROUPS = (("broker", "Môi giới"), ("renter", "Khách thuê"), ("money", "Tiền & gói"), ("system", "Hệ thống"))

# ADMINMENU (Khanh 04/12): the admin menu of the mini app has 13 groups (db/settings.py is the one place that says which
# key sits in which). ``group`` above stays the 4-way split of the API; ``menu`` is only how the page arranges rows.
# Group ids and labels live in webapp/static/v3/pages-admin3.js (MENU). A key missing here falls back to its ``group``.
MENU_OF = {
    "TRUENEST_FEE_ENABLED": "switch", "TRANSLATION_ENABLED": "switch", "LISTING_AI": "switch",
    "REPLY_AI": "switch", "DESC_AI": "switch",
    "PREMIUM_PRICE_VND": "money", "PERSONAL_TRIAL_DAYS": "money", "PILOT_MODE": "money", "PAYMENT_SAFE_MODE": "money",
    "LEAD_PRIORITY_DELAY_SECONDS": "money", "SPONSOR_ENABLED": "money", "SPONSOR_PRICE_VND": "money",
    "SPONSOR_MIN_TOPUP_VND": "money",
    "TRUENEST_FEE_RATE": "money", "TRUENEST_FEE_FLOOR_VND": "money", "TRUENEST_FEE_CAP_VND": "money",
    "TRUENEST_FEE_ON_RENT": "money", "TRUENEST_FEE_SHORT_LEASE_MONTHS": "money", "TRUENEST_FEE_ROUND_VND": "money",
    "TRUENEST_FEE_MAX_SHARE": "money",
    "TRUENEST_FEE_WINDOW_DAYS": "money",
    "PAYMENT_BANK": "pay", "PAYMENT_MOMO": "pay",
    "BROADCAST_DAILY_LIMIT": "broker", "BROADCAST_WEEKLY_LIMIT": "broker", "BROADCAST_COOLDOWN_HOURS": "broker",
    "LISTING_RATE_FREE_PER_HOUR": "broker", "LISTING_RATE_PREMIUM_PER_HOUR": "broker", "SEND_MAX_LISTINGS": "broker",
    "GROUPGATE_ENABLED": "broker", "GROUPGATE_CHAT_ID": "broker", "GROUPGATE_INVITE_LINK": "broker",
    "RENTER_FIRST_NOTICE_MINUTES": "renter", "RENTER_NOTICE_GAP_MINUTES": "renter",
    "RENTER_NO_OFFER_INVITE_MINUTES": "renter", "RENTER_REQUEST_DAYS": "renter",
    "RENTER_STOCK_ENABLED": "renter", "RENTER_STOCK_INVITE_MIN_OFFERS": "renter", "RENTER_STOCK_INVITE_LATE_HOURS": "renter",
    "RENTER_REQUESTS_PER_WEEK": "renter", "RENTER_EDITS_MAX": "renter",
    "RENTERGATE_MODE": "renter", "RENTERGATE_CHAT_ID": "renter", "SHARE_START_DAILY_CAP": "renter",
    "LEAD_BROKERS_PER_ROUND": "match", "LEAD_PRIORITY_MIN_QUALITY": "match", "LEAD_PRIORITY_WINDOW_MINUTES": "match",
    "RENTER_QUIET_START": "quiet", "RENTER_QUIET_END": "quiet",
    "OFFTOPIC_STRIKE_REPEAT": "spam", "PHOTO_DAILY_CAP": "spam", "REMIND_DAILY_CAP": "spam",
    "AI_DAILY_BUDGET_USD": "aibudget", "AI_SHARE_DAILY_USD": "aibudget", "AI_RENTER_DAILY_USD": "aibudget",
    "AI_NEW_BROKER_DAILY_USD": "aibudget",
    "AI_BROKER_DAILY_CAP": "aiuse", "AI_RENTER_DAILY_CAP": "aiuse", "AI_NEW_BROKER_DAILY_CAP": "aiuse",
    "REPLY_AI_DAILY_CAP": "aiuse", "REPLY_AI_GLOBAL_DAILY_CAP": "aiuse",
    "DEBT_GRACE_DAYS": "money", "DEBTGATE_ENABLED": "switch", "BRIDGE_ZALO_ENABLED": "switch",
    "BRIDGE_WA_ENABLED": "switch", "BRIDGE_OFF_NOTICE_VI": "bridge", "BRIDGE_OFF_NOTICE_EN": "bridge",
    "KHO_WEB_PER_MINUTE": "spam", "RENTER_API_PER_MINUTE": "spam", "BROKER_FLOOD_LIMIT": "spam", "FLOOD_LIMIT": "spam",
    "KHO_QUALITY_MIN": "kho", "KHO_REMIND_DAYS": "kho", "KHO_HIDE_DAYS": "kho",
    "BROKER_QUIET_START": "quiet", "BROKER_QUIET_END": "quiet", "CALL_QUIET_START": "quiet", "CALL_QUIET_END": "quiet",
    "DRAFT_REMIND_START": "quiet", "DRAFT_REMIND_END": "quiet",
    "PREMIUM_EXPIRY_NOTICE_DAYS": "pay", "REFERRAL_REWARD_DAYS": "pay", "REFERRAL_MAX_STACK": "pay",
    "REFERRAL_QUALIFY_AGE_DAYS": "pay",
}


# ADMINSETTINGS (Khanh 04/12): knobs that used to be module constants. Every default equals the value that ran before,
# so nothing changes until an admin edits a row. ``legacy`` keeps a test (or an old deploy) that patches the module
# constant working: a constant that differs from the default counts as the env value.
REGISTRY.update({
    "DEBT_GRACE_DAYS": _s("int", 7, "money", "Thời hạn thanh toán phí",
                          "Số ngày sau khi chốt giao dịch mà phí chưa được thanh toán sẽ bị coi là quá hạn.", "ngày", 3, 30,
                          money=True, legacy=("db.deals", "DEBT_GRACE_DAYS")),
    "DEBTGATE_ENABLED": _s("bool", True, "money", "Hạn chế môi giới nợ phí quá hạn",
                           "Khi bật, tin đăng của môi giới nợ phí quá hạn bị giữ lại và môi giới không nhận khách mới. Khi tắt, các hạn chế được gỡ bỏ nhưng khoản nợ vẫn giữ nguyên.", money=True),
    "BRIDGE_ZALO_ENABLED": _s("bool", True, "system", "Cầu Zalo",
                              "Tắt: tin gửi qua cầu Zalo không được xử lý."),
    "BRIDGE_WA_ENABLED": _s("bool", True, "system", "Cầu WhatsApp",
                            "Tắt: tin gửi qua cầu WhatsApp không được xử lý."),
    "BRIDGE_OFF_NOTICE_VI": _s("text", "Kênh Zalo/WhatsApp đang tạm dừng, vui lòng nhắn qua Telegram.", "system", "Câu báo khi cầu tắt (tiếng Việt)",
                               "Gửi cho môi giới khi cầu đang tắt. Để trống thì không gửi gì.", max_len=300),
    "BRIDGE_OFF_NOTICE_EN": _s("text", "The Zalo/WhatsApp channel is paused for now. Please message us on Telegram.", "system", "Câu báo khi cầu tắt (tiếng Anh)",
                               "Bản tiếng Anh của thông báo trên. Để trống nếu không muốn gửi thông báo.", max_len=300),
    "KHO_WEB_PER_MINUTE": _s("int", 60, "system", "Danh mục công khai: giới hạn yêu cầu mỗi phút",
                             "Số lần tối đa một địa chỉ IP được xem danh mục cho thuê công khai trong một phút.", "lần/phút", 10, 1000,
                             legacy=("webapp.kho_public", "PER_MINUTE")),
    "RENTER_API_PER_MINUTE": _s("int", 120, "system", "Ứng dụng khách thuê: giới hạn yêu cầu mỗi phút",
                                "Số yêu cầu tối đa một khách được gửi lên máy chủ trong một phút.", "lần/phút", 20, 2000,
                                legacy=("webapp.server", "RENTER_API_PER_MINUTE")),
    "BROKER_FLOOD_LIMIT": _s("int", 60, "system", "Giới hạn tin nhắn môi giới mỗi phút",
                             "Khi vượt giới hạn này trong một phút, hệ thống bỏ qua các tin nhắn vượt mức của môi giới.", "tin/phút", 10, 1000,
                             legacy=("bot", "BROKER_FLOOD_LIMIT")),
    "FLOOD_LIMIT": _s("int", 20, "system", "Giới hạn tin nhắn khách mỗi phút",
                      "Khi vượt giới hạn này trong một phút, hệ thống bỏ qua các tin nhắn vượt mức của khách.", "tin/phút", 5, 500,
                      legacy=("renter.feat_renter", "FLOOD_LIMIT")),
    "KHO_QUALITY_MIN": _s("int", 65, "system", "Ngưỡng điểm chất lượng tin để hiển thị trên danh mục",
                          "Tin đăng phải có điểm cao hơn ngưỡng này mới hiển thị trên danh mục cho thuê công khai.", "điểm", 30, 95,
                          legacy=("db.public_stock", "QUALITY_MIN")),
    "KHO_REMIND_DAYS": _s("int", 2, "system", "Thời gian chờ nhắc lại tin cũ",
                          "Số ngày từ khi bot hỏi môi giới đến khi nhắc lần hai.", "ngày", 1, 14,
                          legacy=("db.kho_age", "REMIND_AFTER_DAYS")),
    "KHO_HIDE_DAYS": _s("int", 3, "system", "Thời gian chờ ẩn tin cũ sau khi nhắc",
                        "Số ngày từ khi nhắc đến khi tin đăng bị ẩn khỏi danh mục nếu môi giới không trả lời.", "ngày", 1, 14,
                        legacy=("db.kho_age", "HIDE_AFTER_DAYS")),
    "BROKER_QUIET_START": _s("time", "23:00", "broker", "Môi giới: yên lặng ban đêm từ",
                             "Giờ bắt đầu chế độ yên lặng ban đêm do môi giới chọn.",
                             legacy=("db.core", "QUIET_NIGHT", 0)),
    "BROKER_QUIET_END": _s("time", "06:00", "broker", "Môi giới: yên lặng ban đêm đến",
                           "Giờ kết thúc chế độ yên lặng ban đêm do môi giới chọn.",
                           legacy=("db.core", "QUIET_NIGHT", 1)),
    "CALL_QUIET_START": _s("int", 23, "broker", "Bắt đầu giờ không gọi khách",
                           "Từ giờ này, thao tác qua nút Gọi khách bị hoãn đến sáng.", "giờ", 18, 23,
                           legacy=("db.share", "CALL_QUIET_HOURS", 0)),
    "CALL_QUIET_END": _s("int", 6, "broker", "Kết thúc giờ không gọi khách",
                         "Từ giờ này, nút Gọi khách mới được mở lại.", "giờ", 0, 9,
                         legacy=("db.share", "CALL_QUIET_HOURS", 1)),
    "DRAFT_REMIND_START": _s("int", 7, "broker", "Bắt đầu giờ nhắc tin nháp",
                             "Bot chỉ nhắc tin nháp sắp hết hạn trong khung giờ đã thiết lập.", "giờ", 0, 12,
                             legacy=("intake.feat_bridge", "PASTE_EXPIRY_HOURS", 0)),
    "DRAFT_REMIND_END": _s("int", 21, "broker", "Kết thúc giờ nhắc tin nháp",
                           "Sau giờ này, bot không gửi lời nhắc về tin nháp nữa.", "giờ", 13, 23,
                           legacy=("intake.feat_bridge", "PASTE_EXPIRY_HOURS", 1)),
    "PREMIUM_EXPIRY_NOTICE_DAYS": _s("int", 2, "money", "Thời gian thông báo sau khi Premium hết hạn",
                                     "Số ngày kể từ khi gói Premium hết hạn mà bot vẫn gửi thông báo cho môi giới.", "ngày", 1, 14,
                                     money=True, legacy=("db.premium", "PREMIUM_EXPIRY_NOTICE_DAYS")),
    "REFERRAL_REWARD_DAYS": _s("int", 30, "money", "Thưởng giới thiệu: số ngày tặng Premium",
                               "Số ngày sử dụng Premium được tặng mỗi khi giới thiệu đủ số người quy định.", "ngày", 1, 60,
                               money=True, legacy=("db.referral", "REFERRAL_REWARD_DAYS")),
    "REFERRAL_MAX_STACK": _s("int", 3, "money", "Thưởng giới thiệu: số tháng cộng dồn tối đa",
                             "Số tháng thưởng tối đa mà mỗi môi giới được cộng dồn.", "tháng", 1, 6,
                             money=True, legacy=("db.referral", "REFERRAL_MAX_STACK")),
    "REFERRAL_QUALIFY_AGE_DAYS": _s("int", 7, "money", "Thưởng giới thiệu: số ngày tin đăng phải duy trì",
                                    "Tin đăng của người được mời phải duy trì trạng thái đăng ít nhất số ngày này mới được tính.",
                                    "ngày", 3, 30, money=True, legacy=("db.referral", "REFERRAL_QUALIFY_AGE_DAYS")),
})


# ADMINBROKERS (Khanh 05/12): thresholds of the «Cần chú ý» signs on Quản trị › Môi giới. Read only by
# db.admin_brokers. Kept in its own block (after the ADMINSETTINGS block) so it never touches another feature's lines.
REGISTRY.update({
    "ADMIN_QUIET_DAYS": _s("int", 7, "broker", "Ngưỡng thời gian không hoạt động để đánh dấu Cần chú ý (ngày)", "", "", 1, 90),
    "ADMIN_LEAD_REPLY_HOURS": _s("int", 24, "broker", "Thời hạn phản hồi khách TrueNest (giờ)", "", "", 1, 168),
    "ADMIN_VIEWING_STALE_HOURS": _s("int", 24, "broker", "Ngưỡng lịch xem quá giờ chưa ghi nhận kết quả (giờ)", "", "", 1, 168),
    "ADMIN_REVIEW_MIN_COUNT": _s("int", 3, "broker", "Số lượt đánh giá tối thiểu để xét điểm thấp", "", "", 1, 50),
    "ADMIN_PREMIUM_SOON_DAYS": _s("int", 3, "broker", "Ngưỡng cảnh báo Premium sắp hết hạn (ngày)", "", "", 1, 14),
})
MENU_OF.update({k: "broker" for k in ("ADMIN_QUIET_DAYS", "ADMIN_LEAD_REPLY_HOURS", "ADMIN_VIEWING_STALE_HOURS",
                                      "ADMIN_REVIEW_MIN_COUNT", "ADMIN_PREMIUM_SOON_DAYS")})

# LANDING4 (Khanh 06/12): the launch phase the public landing reads (db.landing_public). Changing it does not touch
# GROUPGATE_ENABLED or RENTERGATE_MODE. Label and help approved word for word.
REGISTRY.update({
    "LAUNCH_PHASE": _s("int", 1, "broker", "Giai đoạn ra mắt",
                       "1 = thử với môi giới; 2 = thử với khách thuê; 3 = mở cho mọi người. Landing đọc ô này; "
                       "đổi ô không tự bật/tắt cổng nhóm môi giới hay chế độ khách thuê.", "giai đoạn", 1, 3),
})
MENU_OF["LAUNCH_PHASE"] = "broker"

# AVAIL L1 (Khanh 10/12): «căn còn trống». Labels approved word for word (db/availability_text.py). Read only via
# db.availability. AVAIL_ENABLED left at its default follows TRUENEST_ENV (staging on, prod off: spec 8).
from .availability_text import TEXTS as _AV  # noqa: E402
from .fresh_text import TEXTS as _FT  # noqa: E402
REGISTRY.update({
    "AVAIL_ENABLED": _s("bool", False, "broker", _AV["A20"]["vi"], _AV["A18"]["vi"]),
    "AVAIL_MIN_SHARED_PHOTOS": _s("int", 3, "broker", _AV["A22"]["vi"], "", "ảnh", 2, 6),
    "AVAIL_MAX_PRICE_GAP_PCT": _s("int", 15, "broker", _AV["A23"]["vi"], "", "%", 0, 50),
    "AVAIL_KHO_MARK_RELEASE_DAYS": _s("int", 30, "broker", _AV["A28"]["vi"], "", "ngày", 7, 120),
    "AVAIL_UNCERTAIN_DAYS": _s("int", 15, "broker", _AV["A26"]["vi"], "", "ngày", 7, 60),
    "AVAIL_HIDE_DAYS": _s("int", 21, "broker", _AV["A27"]["vi"], "", "ngày", 15, 120),
    # UI độ tươi (11/12): mốc ưu tiên P, báo trước W; ràng buộc W < P <= UNCERTAIN < HIDE (availability.admin_check).
    "AVAIL_FRESH_UI_ENABLED": _s("bool", False, "broker", _FT["admin.fresh.on"]["vi"], ""),
    "AVAIL_PRIORITY_DAYS": _s("int", 7, "broker", _FT["admin.fresh.p"]["vi"], "", "ngày", 2, 60),
    "AVAIL_WARN_DAYS": _s("int", 2, "broker", _FT["admin.fresh.w"]["vi"], "", "ngày", 1, 14),
})
# HIDENEWPOST 14/12 (Khanh): AVAIL_NEW_POST_DAYS removed from the registry (no code reads it since AVAILFWD).
AVAIL_KEYS = ("AVAIL_ENABLED", "AVAIL_MIN_SHARED_PHOTOS", "AVAIL_MAX_PRICE_GAP_PCT",
              "AVAIL_KHO_MARK_RELEASE_DAYS", "AVAIL_UNCERTAIN_DAYS", "AVAIL_HIDE_DAYS",
              "AVAIL_FRESH_UI_ENABLED", "AVAIL_PRIORITY_DAYS", "AVAIL_WARN_DAYS")
MENU_OF.update({k: "avail" for k in AVAIL_KEYS})


def register_feature_tiers(tiers, names):
    """One bool key per feature: on = only Premium may use it, off = Free may too. Called by db.gate for every feature
    of its table, so a new feature (one more line in gate.FEATURE_TIER) shows up here with no change to this module."""
    for feature, tier in tiers.items():
        if tier not in ("free", "premium"):
            continue
        key = tier_key(feature)
        if key in REGISTRY:
            continue
        REGISTRY[key] = Spec("bool", tier == "premium", "money", "%s: chỉ Premium" % names.get(feature, feature),
                             "Khi bật, chỉ môi giới dùng gói Premium được sử dụng tính năng. Khi tắt, môi giới dùng gói Miễn phí cũng có thể sử dụng.",
                             money=True)
        MENU_OF[key] = "tiers"


def tier_key(feature):
    return "TIER_PREMIUM_" + str(feature).upper()

# Never editable and never readable through this module: tokens, API keys, chat ids, owner ids, paths, ports and the
# auth rules (inventory section 2). PLATFORM_FEE_RATE is the old fee, kept only to read deals made before DEAL30.
SECRET_KEYS = frozenset({
    "TELEGRAM_BOT_TOKEN", "BOT_TOKEN", "RENTER_BOT_TOKEN", "ANTHROPIC_API_KEY", "ANTHROPIC_WORKSPACE_ID",
    "R2_ACCOUNT_ID", "R2_TOKEN_FILE", "R2_BUCKET", "R2_PUBLIC_BASE", "R2_PHOTOS_ENABLED",
    "ADMIN_TELEGRAM_ID", "UNLIMITED_TELEGRAM_IDS", "SECRETARY_TEST_IDS", "BROKER_GROUP_ID", "BOARD_CHANNEL_ID",
    "BOT_DB_PATH", "MARKET_CELLS_PATH", "PHOTO_DIR", "TRUENEST_LOG_DIR",
    "BOT_LOCK_PORT", "WEBAPP_PORT", "WEBAPP_HOST", "WEBAPP_URL", "WEBAPP_DEV", "INIT_DATA_MAX_AGE", "BOT_USERNAME",
    "PLATFORM_FEE_RATE",
})

# path -> (loaded_at, {key: raw json text}); ``warned`` keeps broken rows from flooding the log.
_cache: dict[str, tuple[float, dict]] = {}
_warned: set = set()


def _path(path):
    return path or config.DB_PATH


def _spec(key):
    if key in SECRET_KEYS:
        raise SettingError("not_editable", key)
    spec = REGISTRY.get(key)
    if spec is None:
        raise SettingError("unknown_key", key)
    return spec


# --- value checks -----------------------------------------------------------------------------------------------

def _coerce(spec, key, value):
    """Strict check of an incoming value; returns the clean value or raises bad_type / out_of_range."""
    t = spec.type
    if t == "bool":
        if not isinstance(value, bool):
            raise SettingError("bad_type", key)
        return value
    if t in ("int", "float"):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise SettingError("bad_type", key)
        if t == "int":
            if isinstance(value, float):
                if value != int(value):
                    raise SettingError("bad_type", key)
                value = int(value)
        else:
            value = float(value)
        if value != value or value in (float("inf"), float("-inf")):
            raise SettingError("bad_type", key)
        if (spec.min is not None and value < spec.min) or (spec.max is not None and value > spec.max):
            raise SettingError("out_of_range", key)
        return value
    if t == "time":
        if not isinstance(value, str) or not _TIME_RE.match(value):
            raise SettingError("bad_type", key)
        return value
    if not isinstance(value, str):
        raise SettingError("bad_type", key)
    value = value.strip()
    if len(value) > spec.max_len:
        raise SettingError("out_of_range", key)
    return value


def _valid(spec, key, value):
    try:
        return True, _coerce(spec, key, value)
    except SettingError:
        return False, None


def _parse_env(spec, raw):
    """A value from the environment, or None when it does not parse."""
    if raw is None:
        return None
    t = spec.type
    raw = raw.strip()
    try:
        if t == "bool":
            low = raw.lower()
            if low == "1" or (low == "true" and not spec.env_one_only):
                return True
            if low in ("0", "false"):
                return False
            return None
        if t == "int":
            return int(raw)
        if t == "float":
            return float(raw)
        if t == "time":
            return raw if _TIME_RE.match(raw) else None
        return raw[:spec.max_len]
    except ValueError:
        return None


def _legacy_value(spec):
    """A legacy module constant that differs from the default counts as the env value (spec 5, last paragraph)."""
    if not spec.legacy:
        return None
    mod = sys.modules.get(spec.legacy[0])
    if mod is None:
        return None
    try:
        val = getattr(mod, spec.legacy[1])
        if len(spec.legacy) > 2 and spec.legacy[2] is not None:
            val = val[spec.legacy[2]]
        if len(spec.legacy) > 3:
            val = val / spec.legacy[3]
            val = int(val) if val == int(val) else val
    except (AttributeError, KeyError, TypeError):
        return None
    if isinstance(val, bool) != (spec.type == "bool") or val == spec.default:
        return None
    return val


def _resolve(key, spec, rows, path=None):
    """(value, source) with ``rows`` = {key: raw json text} already loaded."""
    raw = rows.get(key)
    if raw is not None:
        try:
            ok, val = _valid(spec, key, json.loads(raw))
        except ValueError:
            ok, val = False, None
        if ok:
            return val, "db"
        mark = (path, key, raw)
        if mark not in _warned:
            _warned.add(mark)
            log.warning("settings: row %s is broken or out of range, using the default", key)
    env = _parse_env(spec, os.environ.get(key))
    if env is not None:
        return env, "env"
    legacy = _legacy_value(spec)
    if legacy is not None:
        return legacy, "env"
    return _default_of(key, spec), "code"


# AVAILOFF 14/12: a key whose code default depends on the environment (staging on, prod off). The effective default is
# resolved here, so Quản trị shows the value that really runs and settings.set compares against it.
ENV_DEFAULTS = {
    "AVAIL_ENABLED": lambda: os.environ.get("TRUENEST_ENV", "").strip().lower() == "staging",
}


def _default_of(key, spec):
    fn = ENV_DEFAULTS.get(key)
    if fn is not None:
        try:
            return bool(fn())
        except Exception:
            return spec.default
    return spec.default


# --- table access -----------------------------------------------------------------------------------------------

def _ensure_tables(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL, "
                 "updated_at REAL NOT NULL, updated_by INTEGER NOT NULL)")
    conn.execute("CREATE TABLE IF NOT EXISTS settings_audit (id INTEGER PRIMARY KEY AUTOINCREMENT, key TEXT NOT NULL, "
                 "old_value TEXT, new_value TEXT, old_source TEXT NOT NULL, actor_id INTEGER NOT NULL, "
                 "source TEXT NOT NULL, at REAL NOT NULL)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_settings_audit_at ON settings_audit(at)")


def _load_rows(path):
    try:                  # TERMSYNC 08/12: a Terms version whose 7 days have passed becomes the setting value first
        from . import terms_sync
        terms_sync.apply_due(path)
    except Exception:
        pass
    try:
        with closing(connect(path)) as conn:
            return {r[0]: r[1] for r in conn.execute("SELECT key, value FROM settings").fetchall()}
    except Exception:          # no table yet / unreadable file: behave as "no rows", never break the bot
        return {}


def _rows(path):
    p = _path(path)
    now = _clock()
    hit = _cache.get(p)
    if hit is not None and now - hit[0] < CACHE_SECONDS:
        return hit[1]
    rows = _load_rows(p)
    _cache[p] = (now, rows)
    return rows


def _invalidate(path):
    _cache.pop(_path(path), None)


def _pilot_enabled(path):
    from . import gate
    return bool(gate.pilot_mode_status(path)["enabled"])


# --- public API -------------------------------------------------------------------------------------------------

def get(key, path=None):
    spec = _spec(key)
    if spec.storage == "pilot_mode":
        return _pilot_enabled(path)
    return _resolve(key, spec, _rows(path), _path(path))[0]


def source_of(key, path=None):
    spec = _spec(key)
    if spec.storage == "pilot_mode":
        return "db"
    return _resolve(key, spec, _rows(path), _path(path))[1]


def describe(path=None):
    items = []
    for key, spec in REGISTRY.items():
        if spec.storage == "pilot_mode":
            value, source = _pilot_enabled(path), "db"
        else:
            value, source = _resolve(key, spec, _rows(path), _path(path))
        items.append({"key": key, "value": value, "source": source, "default": _default_of(key, spec), "type": spec.type,
                      "min": spec.min, "max": spec.max, "group": spec.group, "menu": MENU_OF.get(key, spec.group), "label_vi": spec.label_vi,
                      "help_vi": spec.help_vi, "unit_vi": spec.unit_vi, "money": spec.money,
                      "scale": spec.scale, "max_len": spec.max_len})
    return items


def _jdump(value):
    return json.dumps(value, ensure_ascii=False)


def history(limit=50, key=None, path=None):
    sql = "SELECT id, key, old_value, new_value, old_source, actor_id, source, at FROM settings_audit"
    args = []
    if key:
        sql += " WHERE key = ?"
        args.append(key)
    sql += " ORDER BY id DESC LIMIT ?"
    args.append(int(limit))
    try:
        with closing(connect(_path(path))) as conn:
            rows = conn.execute(sql, args).fetchall()
    except Exception:
        return []
    out = []
    for r in rows:
        def load(raw):
            if raw is None:
                return None
            try:
                return json.loads(raw)
            except ValueError:
                return raw
        out.append({"id": r[0], "key": r[1], "old_value": load(r[2]), "new_value": load(r[3]),
                    "old_source": r[4], "actor_id": r[5], "source": r[6], "at": r[7]})
    return out


def _check_admin(actor, key):
    if not config.is_admin(actor):
        raise SettingError("not_admin", key)


def log_change(conn, key, old, new, old_source, actor, source, at):
    """Append one audit row on ``conn`` (the caller commits). ``new`` None = back to the default."""
    _ensure_tables(conn)
    conn.execute("INSERT INTO settings_audit (key, old_value, new_value, old_source, actor_id, source, at) "
                 "VALUES (?,?,?,?,?,?,?)",
                 (key, _jdump(old), None if new is None else _jdump(new), old_source, actor, source, at))


def _record_fee_version(conn, key, new, rows, actor, at, path):
    """FEEVERSION (Khanh 06/12): a real change of the fee rate or window makes a new fee-terms version, on the same
    transaction as the settings row and pointing at its settings_audit row (written just before by log_change)."""
    from . import broker_terms
    if key not in broker_terms.FEE_KEYS:
        return None
    values = {}
    for k in broker_terms.FEE_KEYS:
        values[k] = new if k == key else _resolve(k, _spec(k), rows, path)[0]
    audit_id = conn.execute("SELECT MAX(id) FROM settings_audit WHERE key=?", (key,)).fetchone()[0]
    version = broker_terms.record_fee_version(conn, values["TRUENEST_FEE_RATE"], values["TRUENEST_FEE_WINDOW_DAYS"],
                                              at, actor, audit_id)
    from . import consent
    consent.queue_fee_notices(conn, version, at)       # RECONSENT 06/12: one Daisy message per older acceptor
    return version


def _queue_fee_on_notices(conn, at, path):
    """Queue approved C3 notices on the caller's settings transaction."""
    from .broker_terms import fee_on_text
    url = (config.WEBAPP_URL or "").rstrip("/") + "/v3/terms"
    try:
        broker_ids = [r[0] for r in conn.execute(
            "SELECT DISTINCT broker_id FROM broker_terms_acceptance").fetchall()]
    except Exception:
        broker_ids = []
    for broker_id in broker_ids:
        payload = {"broker_id": broker_id, "text": fee_on_text(broker_id, at, path=path),
                   "parse_mode": None, "reply_markup": {"inline_keyboard": [[{
                       "text": FEETOGGLE_TEXT["notice_button_vi"], "web_app": {"url": url}}]]}}
        conn.execute("INSERT OR IGNORE INTO outbox_notifications "
                     "(id, ntype, request_id, payload, created_at) VALUES (?, ?, ?, ?, ?)",
                     (f"fee-on:{int(at)}:{broker_id}", "broker_text", str(broker_id),
                      json.dumps(payload, ensure_ascii=False), at))


RENTERGATE_GROUP_TEXT_VI = ("Chế độ 2 cần mã nhóm khách thử nghiệm là số âm (ví dụ -100…). "
                            "Đặt «Mã nhóm khách thử nghiệm» trước rồi chọn chế độ 2.")


def rentergate_chat_ok(raw):
    """RENTERGATE: a Telegram group id is a negative integer."""
    try:
        return int(str(raw).strip()) < 0
    except (TypeError, ValueError):
        return False


def _rentergate_check(key, clean, path):
    """RENTERGATE (05/12): mode 2 needs a negative group id; a group id that is set must be a negative number."""
    if key == "RENTERGATE_CHAT_ID":
        if clean and not rentergate_chat_ok(clean):
            raise SettingError("bad_group_id", key, RENTERGATE_GROUP_TEXT_VI)
        if not clean and int(get("RENTERGATE_MODE", path) or 1) == 2:
            raise SettingError("bad_group_id", key, RENTERGATE_GROUP_TEXT_VI)
    elif key == "RENTERGATE_MODE" and clean == 2 and not rentergate_chat_ok(get("RENTERGATE_CHAT_ID", path)):
        raise SettingError("bad_group_id", key, RENTERGATE_GROUP_TEXT_VI)


def set(key, value, actor, source="webapp", path=None):   # noqa: A001 - the name is fixed by the DEAL30 contract
    spec = _spec(key)
    _check_admin(actor, key)
    clean = _coerce(spec, key, value)
    _rentergate_check(key, clean, path)
    from . import availability
    if not availability.admin_check(key, clean, path):       # AVAIL: hide must stay above "uncertain" (spec 8)
        raise SettingError("out_of_range", key)
    if spec.storage == "pilot_mode":
        from . import gate
        old = _pilot_enabled(path)
        if old == clean:
            return {"key": key, "old": old, "new": clean, "changed": False, "source": "db"}
        res = gate.set_pilot_mode(actor, clean, path=path, source=source)    # writes the audit row itself
        if res.get("kind") != "ok":
            raise SettingError("not_admin", key)
        return {"key": key, "old": old, "new": clean, "changed": True, "source": "db"}
    p = _path(path)
    with closing(connect(p)) as conn:
        _ensure_tables(conn)
        try:
            conn.execute("BEGIN IMMEDIATE")
            rows = {r[0]: r[1] for r in conn.execute("SELECT key, value FROM settings").fetchall()}
            old, old_source = _resolve(key, spec, rows, p)
            if old == clean and old_source == "db":
                conn.rollback()
                return {"key": key, "old": old, "new": clean, "changed": False, "source": "db"}
            if old == clean:
                conn.rollback()
                return {"key": key, "old": old, "new": clean, "changed": False, "source": old_source}
            now = _now()
            conn.execute("INSERT INTO settings (key, value, updated_at, updated_by) VALUES (?,?,?,?) "
                         "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at, "
                         "updated_by=excluded.updated_by", (key, _jdump(clean), now, actor))
            log_change(conn, key, old, clean, old_source, actor, source, now)
            _record_fee_version(conn, key, clean, rows, actor, now, p)
            if key == "TRUENEST_FEE_ENABLED" and not bool(old) and bool(clean):
                _queue_fee_on_notices(conn, now, p)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
    _invalidate(p)
    return {"key": key, "old": old, "new": clean, "changed": True, "source": "db"}


def reset(key, actor, source="webapp", path=None):
    spec = _spec(key)
    _check_admin(actor, key)
    if spec.storage == "pilot_mode":
        return set(key, bool(_default_of(key, spec)), actor, source=source, path=path)
    p = _path(path)
    with closing(connect(p)) as conn:
        _ensure_tables(conn)
        try:
            conn.execute("BEGIN IMMEDIATE")
            rows = {r[0]: r[1] for r in conn.execute("SELECT key, value FROM settings").fetchall()}
            old, old_source = _resolve(key, spec, rows, p)
            if key not in rows:
                conn.rollback()
                return {"key": key, "old": old, "new": old, "changed": False, "source": old_source}
            conn.execute("DELETE FROM settings WHERE key = ?", (key,))
            new, new_source = _resolve(key, spec, {}, p)
            now = _now()
            log_change(conn, key, old, None, old_source, actor, source, now)
            if new != old:
                _record_fee_version(conn, key, new, rows, actor, now, p)
            if key == "TRUENEST_FEE_ENABLED" and not bool(old) and bool(new):
                _queue_fee_on_notices(conn, now, p)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
    _invalidate(p)
    return {"key": key, "old": old, "new": new, "changed": True, "source": new_source}


# --- shared helpers for the call sites -------------------------------------------------------------------------

def _minutes(text):
    hour, minute = text.split(":")
    return int(hour) * 60 + int(minute)


def quiet_bounds(path=None):
    """(start, end) of the renter quiet hours in minutes after midnight, Vietnam time."""
    return _minutes(get("RENTER_QUIET_START", path)), _minutes(get("RENTER_QUIET_END", path))


def is_quiet_minute(minute_of_day, path=None):
    """True when the minute of the day falls inside the renter quiet hours (start == end means never quiet)."""
    start, end = quiet_bounds(path)
    if start == end:
        return False
    if start > end:
        return minute_of_day >= start or minute_of_day < end
    return start <= minute_of_day < end
