"""LANDING4 step 1 (Khanh 05-06/12/2026): one public path with every landing number, the launch phase setting, the
admin warning when a setting differs from the fixed Terms page, the landing/ build and the Pages Function rules.

Run:  python -m pytest tests/test_landing4.py --timeout=120 -q
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import http.client
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from test_backend_hardening import HTTPCase, DBCase

from core import config
from db import landing_public, settings

ROOT = Path(__file__).resolve().parents[1]
LANDING = ROOT / "landing"
sys.path.insert(0, str(LANDING))
import build as LB  # noqa: E402

ADMIN = 999001
GROUP = "-1005734673709"
LINK = "https://t.me/+examplelink"
NODE = shutil.which("node")
PAGES = ("index.html", "TrueNest-hoi-dap.html", "TrueNest-dieu-khoan.html")
BOT = "https://t.me/truenest_assistant_stagingbot"


def _set(key, value):
    with patch.object(config, "ADMIN_TELEGRAM_ID", ADMIN):
        settings.set(key, value, ADMIN)


def _build(numbers=None):
    out = Path(tempfile.mkdtemp(prefix="tn_landing4_"))
    LB.build(out / "dist", "staging", numbers)
    return out / "dist"


def _node(script):
    res = subprocess.run([NODE, "--input-type=module", "-e", script], capture_output=True, text=True,
                         encoding="utf-8", timeout=60, cwd=str(LANDING))
    assert res.returncode == 0, res.stderr
    return json.loads(res.stdout.strip().splitlines()[-1])


# ------------------------------------------------------------------------------------------- server: one path ----

class TestPublicLanding(HTTPCase):
    def get(self, path="/api/public/landing", origin="https://truenest.vn"):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=15)
        try:
            conn.request("GET", path, headers={"Origin": origin} if origin else {})
            r = conn.getresponse()
            raw = r.read().decode("utf-8")
            return r.status, {k.lower(): v for k, v in r.getheaders()}, raw
        finally:
            conn.close()

    def test_every_number_follows_the_admin_page(self):
        for key, value in (("PREMIUM_PRICE_VND", 199000), ("PERSONAL_TRIAL_DAYS", 7), ("TRUENEST_FEE_RATE", 0.25),
                           ("TRUENEST_FEE_WINDOW_DAYS", 60), ("DEBT_GRACE_DAYS", 5), ("LISTING_RATE_FREE_PER_HOUR", 12),
                           ("LISTING_RATE_PREMIUM_PER_HOUR", 40), ("PHOTO_DAILY_CAP", 300), ("SEND_MAX_LISTINGS", 4),
                           ("BROADCAST_DAILY_LIMIT", 2), ("BROADCAST_WEEKLY_LIMIT", 8), ("BROADCAST_COOLDOWN_HOURS", 4),
                           ("LAUNCH_PHASE", 2)):
            _set(key, value)
        status, _h, raw = self.get()
        self.assertEqual(status, 200)
        body = json.loads(raw)
        want = {"premium_price_vnd": 199000, "trial_days": 7, "fee_rate_pct": 25.0, "fee_window_days": 60,
                "debt_grace_days": 5, "listing_rate_free_per_hour": 12, "listing_rate_premium_per_hour": 40,
                "photo_daily_cap": 300, "send_max_listings": 4, "broadcast_daily_limit": 2,
                "broadcast_weekly_limit": 8, "broadcast_cooldown_hours": 4, "phase": "renter_trial"}
        self.assertEqual({k: body[k] for k in want}, want)

    def test_fee_waived_when_fee_off_or_trial_on(self):
        self.assertTrue(json.loads(self.get()[2])["fee_waived"])            # fee off by default (registry)
        _set("TRUENEST_FEE_ENABLED", True)
        _set("PILOT_MODE", False)
        self.assertFalse(json.loads(self.get()[2])["fee_waived"])
        _set("PILOT_MODE", True)
        self.assertTrue(json.loads(self.get()[2])["fee_waived"])

    def test_only_public_fields_never_the_group_id_or_accounts(self):
        _set("GROUPGATE_CHAT_ID", GROUP)
        _set("GROUPGATE_INVITE_LINK", LINK)
        _set("PAYMENT_BANK", "Vietcombank 0123456789 SECRET")
        with patch.object(config, "BOT_USERNAME", "truenest_assistant_stagingbot"),                 patch.dict(os.environ, {"GROUPGATE_ENABLED": "1"}):
            _s, _h, raw = self.get()
        body = json.loads(raw)
        self.assertEqual(set(body), set(LB.NUMBER_FIELDS) | set(LB.TEXT_FIELDS) | {"phase", "fee_waived", "groupgate", "invite_link", "bot_url", "terms_pending_changes_en"})
        self.assertEqual((body["groupgate"], body["invite_link"], body["bot_url"]), (True, LINK, BOT))
        self.assertNotIn(GROUP[4:], raw)
        self.assertNotIn("SECRET", raw)

    def test_bad_bot_name_gives_no_link(self):
        with patch.object(config, "BOT_USERNAME", "x y"):
            self.assertEqual(json.loads(self.get()[2])["bot_url"], "")

    def test_cors_only_for_the_landing_and_one_minute_cache(self):
        _s, h, _raw = self.get()
        self.assertEqual(h.get("access-control-allow-origin"), "https://truenest.vn")
        self.assertIn("max-age=60", h.get("cache-control", ""))
        _s, h, _raw = self.get(origin="https://evil.example")
        self.assertNotIn("access-control-allow-origin", h)
        _s, h, _raw = self.get("/api/public/config")           # the old path keeps its 5 minutes
        self.assertIn("max-age=300", h.get("cache-control", ""))

    def test_old_paths_still_answer(self):
        for path in ("/api/public/config", "/api/public/pricing"):
            self.assertEqual(self.get(path)[0], 200, path)


# ------------------------------------------------------------------------------------ launch phase + Terms ----

class TestPhaseAndTerms(DBCase):
    def test_phase_setting_text_and_range(self):
        spec = settings.REGISTRY["LAUNCH_PHASE"]
        self.assertEqual(spec.label_vi, "Giai đoạn ra mắt")          # Khanh 06/12, approved word for word
        self.assertEqual(spec.help_vi, "1 = thử với môi giới; 2 = thử với khách thuê; 3 = mở cho mọi người. Landing "
                                       "đọc ô này; đổi ô không tự bật/tắt cổng nhóm môi giới hay chế độ khách thuê.")
        self.assertEqual((spec.default, spec.min, spec.max, settings.MENU_OF["LAUNCH_PHASE"]), (1, 1, 3, "broker"))
        self.assertEqual(landing_public.phase(), "broker_trial")
        _set("LAUNCH_PHASE", 3)
        self.assertEqual(landing_public.phase(), "open")
        with self.assertRaises(settings.SettingError):
            _set("LAUNCH_PHASE", 4)

    def test_phase_does_not_move_the_other_switches(self):
        before = (settings.get("GROUPGATE_ENABLED"), settings.get("RENTERGATE_MODE"))
        _set("LAUNCH_PHASE", 3)
        self.assertEqual((settings.get("GROUPGATE_ENABLED"), settings.get("RENTERGATE_MODE")), before)

    def test_defaults_agree_with_the_numbers_printed_at_build(self):
        # TERMSYNC 08/12: the Terms page prints no fixed number; TERMS_PRINTED is what a build without the server prints
        for key, printed in landing_public.TERMS_PRINTED.items():
            self.assertAlmostEqual(float(settings.get(key)), float(printed), msg=key)

    @unittest.skipUnless(NODE, "node not installed")
    def test_limits_apply_at_once_money_waits_7_days_09_12(self):
        # LIMITS-LIVE 09/12: a limit saved in the admin page is the number in force for the public JSON and for the
        # page (python build and logic.mjs print it alike); a money number still waits 7 days (terms_sync).
        from db import terms_sync
        _set("PHOTO_DAILY_CAP", 750)
        with patch.object(config, "ADMIN_TELEGRAM_ID", ADMIN):
            res = terms_sync.schedule({"TRUENEST_FEE_RATE": 0.25}, ADMIN, path=self.path)
        pub = landing_public.public_numbers()
        self.assertEqual(pub["photo_daily_cap"], 750)                                   # at once
        self.assertEqual(pub["fee_rate_pct"], 30)                                       # still the old fee ...
        self.assertTrue(pub["terms_pending_date"], res)                                 # ... with a «Thay đổi từ» note
        html = (_build({k: v for k, v in pub.items()}) / "TrueNest-dieu-khoan.html").read_text(encoding="utf-8")
        self.assertIn("<!--n:photo_daily_cap-->750<!--/n-->", html)
        self.assertIn("<!--n:photo_daily_cap:en-->750<!--/n-->", html)
        out = _node("""
import { plan, commentNumber } from './lib/logic.mjs';
const p = plan(%s);
console.log(JSON.stringify([commentNumber(p, 'n:photo_daily_cap'), commentNumber(p, 'n:photo_daily_cap:en')]));
""" % json.dumps(pub))
        self.assertEqual(out, ["750", "750"])
        self.assertNotIn("PHOTO_DAILY_CAP", landing_public.TERMS_MONEY_KEYS)

    def test_admin_settings_api_carries_the_pending_state(self):
        from webapp import api_admin
        with patch.object(config, "ADMIN_TELEGRAM_ID", ADMIN):
            body, status = api_admin.get_settings_api(ADMIN, True)
        self.assertEqual(status, 200)
        tc = body["terms_check"]
        self.assertEqual((tc["delay_days"], tc["pending"], tc["money_keys"]),
                         (7, None, [  # FEERENT 11/12: the rent switch and its numbers wait 7 days like the others (terms_sync.KEYS)
                             "PREMIUM_PRICE_VND", "TRUENEST_FEE_RATE", "TRUENEST_FEE_FLOOR_VND", "TRUENEST_FEE_CAP_VND",
                             "TRUENEST_FEE_WINDOW_DAYS", "DEBT_GRACE_DAYS", "TRUENEST_FEE_ON_RENT",
                             "TRUENEST_FEE_SHORT_LEASE_MONTHS", "TRUENEST_FEE_ROUND_VND", "TRUENEST_FEE_MAX_SHARE"]))


class TestTermsPageMatchesConstant(unittest.TestCase):
    """TERMSYNC 08/12 + LIMITS-LIVE 09/12: every number of the Terms page is live (<!--n:field-->) and prints the build
    defaults (landing_public.TERMS_PRINTED); the four money numbers wait 7 days (terms_sync), the seven limits apply at once."""
    MONEY = {"PREMIUM_PRICE_VND", "TRUENEST_FEE_RATE", "TRUENEST_FEE_WINDOW_DAYS", "DEBT_GRACE_DAYS"}
    LIMITS = {"LISTING_RATE_FREE_PER_HOUR": "listing_rate_free_per_hour", "LISTING_RATE_PREMIUM_PER_HOUR": "listing_rate_premium_per_hour",
              "PHOTO_DAILY_CAP": "photo_daily_cap", "SEND_MAX_LISTINGS": "send_max_listings",
              "BROADCAST_DAILY_LIMIT": "broadcast_daily_limit", "BROADCAST_WEEKLY_LIMIT": "broadcast_weekly_limit",
              "BROADCAST_COOLDOWN_HOURS": "broadcast_cooldown_hours",
              "SHARE_START_DAILY_CAP": "source_daily_cap"}      # TERMS8: the eighth live limit (Điều 8.5)

    def test_the_seven_limits_are_live_not_fixed(self):
        html = (_build() / "TrueNest-dieu-khoan.html").read_text(encoding="utf-8")
        self.assertNotIn("<!--terms:", html)                                  # no fixed mark is left
        self.assertEqual(set(landing_public.TERMS_PRINTED) - self.MONEY, set(self.LIMITS))
        for key, field in self.LIMITS.items():
            printed = landing_public.TERMS_PRINTED[key]
            found = re.findall(r"<!--n:%s(?::en)?-->([0-9.,]+)<!--/n-->" % field, html)
            self.assertGreaterEqual(len(found), 2, field)                    # Vietnamese and English
            self.assertEqual({int(re.sub(r"[.,]", "", t)) for t in found}, {printed}, field)

    def test_a_new_limit_reaches_the_terms_page_and_the_json_at_once(self):
        html = (_build({"photo_daily_cap": 750}) / "TrueNest-dieu-khoan.html").read_text(encoding="utf-8")
        self.assertIn("Tối đa <span class=\"num\"><!--n:photo_daily_cap-->750<!--/n--></span> ảnh mỗi ngày", html)
        self.assertIn("Up to <span class=\"num\"><!--n:photo_daily_cap:en-->750<!--/n--></span> photos a day", html)

    def test_money_numbers_are_live_and_print_the_defaults(self):
        html = (_build() / "TrueNest-dieu-khoan.html").read_text(encoding="utf-8")
        for field, printed in (("premium_price_vnd", "149.000 ₫"), ("fee_rate_pct", "30"), ("fee_window_days", "90"),
                               ("debt_grace_days", "7")):
            self.assertIn("<!--n:%s-->%s<!--/n-->" % (field, printed), html, field)
        self.assertIn("<!--n:premium_price_vnd:en-->149,000 ₫<!--/n-->", html)
        self.assertIn("Áp dụng từ ngày <!--n:terms_effective_date-->06/12/2026<!--/n-->", html)
        self.assertIn("Applies from <!--n:terms_effective_date:en-->06/12/2026<!--/n-->", html)
        self.assertEqual(html.count("data-terms-pending hidden"), 2)         # the «Thay đổi từ» block, shown only when one waits


# ---------------------------------------------------------------------------------------------- the build ----

class TestLandingBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dist = _build()
        cls.html = {n: (cls.dist / n).read_text(encoding="utf-8") for n in PAGES}

    def test_every_sentence_of_the_table_is_used_and_nothing_is_left(self):
        table = json.loads((LANDING / "src" / "strings.json").read_text(encoding="utf-8"))
        used = set()
        for f in list((LANDING / "src" / "pages").glob("*.html")) + list((LANDING / "src" / "partials").glob("*.html")):
            used |= set(re.findall(r"\{\{(?:vi|en):([A-Za-z0-9_.-]+)\}\}", f.read_text(encoding="utf-8")))
        self.assertEqual(used, set(table))
        for name, html in self.html.items():
            self.assertNotIn("{{", html, name)

    def test_og_head_has_english_values_from_the_table(self):
        head = self.html["index.html"][:self.html["index.html"].index("</head>")]
        for want in ('property="og:image" content="https://truenest.vn/og-landing.jpg" data-en="https://truenest.vn/og-landing-en.jpg"',
                     'property="og:locale" content="vi_VN" data-en="en_US"',
                     'property="og:title" content="TrueNest · Kết nối môi giới và người thuê" data-en="TrueNest · Connecting agents and renters"',
                     'property="og:description" content="Kết nối môi giới và người thuê. Tối ưu hóa hành trình tìm và cho thuê bất động sản." '
                     'data-en="Connecting agents and renters. A better journey for finding and leasing property."'):
            self.assertIn(want, head)
        table = json.loads((LANDING / "src" / "strings.json").read_text(encoding="utf-8"))
        self.assertEqual(table["og.desc"]["en"], table["ft.tag_kh"]["en"])        # an English sentence already on the landing

    def test_og_on_the_two_legal_pages(self):
        # coordinator 06/12: link previews for FAQ + Terms; title = the page <title>, English = the page's own h1 sentence
        for name, url, en_title in (("TrueNest-hoi-dap.html", "https://truenest.vn/TrueNest-hoi-dap", "TrueNest · Frequently asked questions"),
                                    ("TrueNest-dieu-khoan.html", "https://truenest.vn/TrueNest-dieu-khoan", "TrueNest · Terms of use")):
            head = self.html[name][:self.html[name].index("</head>")]
            title = re.search(r"<title>([^<]*)</title>", head).group(1)
            for want in ('property="og:title" content="%s" data-en="%s"' % (title, en_title),
                         'property="og:url" content="%s" data-en="%s?lang=en"' % (url, url),
                         'property="og:image" content="https://truenest.vn/og-landing.jpg" data-en="https://truenest.vn/og-landing-en.jpg"',
                         'property="og:locale" content="vi_VN" data-en="en_US"'):
                self.assertIn(want, head, name)
            self.assertNotIn("og:description", head, name)      # no description sentence yet: not composed here

    def test_one_stylesheet_no_client_scripts(self):
        for name, html in self.html.items():
            self.assertEqual(len(re.findall(r'<link rel="stylesheet" href="site\.css\?v=[0-9a-f]{8}">', html)), 1, name)
            self.assertNotIn("<style", html, name)
            for gone in ("price.js", "gate.js", "data-price", "staging.truenest.vn"):
                self.assertNotIn(gone, html, (name, gone))
        self.assertRegex(self.html["index.html"], r'<html lang="vi" data-palette="cl" data-pg="home">')
        self.assertRegex(self.html["TrueNest-hoi-dap.html"], r'data-pg="legal"')

    def test_shared_header_footer_and_gate_block(self):
        from account import groupgate_text as gt
        counts = {}
        for name, html in self.html.items():
            self.assertNotIn('href="%s"' % BOT, html, name)          # gate on by default: no link opens the bot
            links = re.findall(r'<a [^>]*data-bot="([^"]+)"[^>]*>', html)
            hrefs = re.findall(r'<a [^>]*href="([^"]+)"[^>]*data-bot=', html)
            counts[name] = len(links)
            self.assertTrue(all(u == BOT for u in links), name)
            self.assertTrue(all(h == "#mg-tham-gia" for h in hrefs) and len(hrefs) == len(links), name)
            self.assertEqual(html.count('id="mg-tham-gia"'), 1, name)
            self.assertEqual(html.count("data-gg-join"), 1, name)
            for key in ("LANDING_TEXT", "LANDING_NO_LINK", "JOIN_BUTTON"):
                for lang in ("vi", "en"):
                    self.assertIn(gt.TEXTS[key][lang], html, (name, key, lang))
        self.assertEqual(counts, {"index.html": 4, "TrueNest-hoi-dap.html": 3, "TrueNest-dieu-khoan.html": 2})

    def test_waiver_sentences_word_for_word(self):
        # Khanh 06/12: the three sentences already on the landing, shown only while the fee is waived
        spans = {n: re.findall(r'<span data-when="fee_waived">(.*?)</span>', h) for n, h in self.html.items()}
        # Khanh 06/12: the «Phí giới thiệu khách» block is gone and the Free plan's * note has no waiver sentence
        self.assertEqual(spans["index.html"], [])
        self.assertEqual(spans["TrueNest-hoi-dap.html"], [" Trong giai đoạn thử nghiệm, TrueNest chưa thu phí này và sẽ báo trước khi bắt đầu thu.",
                                                          " During the trial period, TrueNest does not charge this fee and will tell you before it starts charging."] * 2)
        self.assertEqual(spans["TrueNest-dieu-khoan.html"], [])

    def test_waiver_printed_hidden_when_the_fee_is_charged(self):
        html = (_build({"fee_waived": False}) / "index.html").read_text(encoding="utf-8")
        self.assertEqual(html.count('<span data-when="fee_waived" hidden>'), 0)   # Hỏi đáp keeps its own

    def test_khanh_copy_edits_06_12(self):
        """LANDINGGOPY 06/12: Khanh's approved copy (list A, C; B not done)."""
        idx, hd, dk = (self.html[n] for n in ("index.html", "TrueNest-hoi-dap.html", "TrueNest-dieu-khoan.html"))
        # 19: Free plan ends with the TrueNest-clients group, the highlighted line, then the note with admin numbers
        free = idx[idx.index('id="plan-free"'):idx.index('id="plan-pre"')]
        # LANDFIX lan 4 (Khanh 11/12): tab Miễn phí chia nhóm (Khách, Vận hành); câu «Nhận khách tìm thuê…*» là mục đầu nhóm Khách
        self.assertNotIn('class="hlbox"', free)
        self.assertIn('<span data-l="vi">Nhận khách tìm thuê qua hệ thống TrueNest, phù hợp với danh mục cho thuê của bạn*</span>', free)
        self.assertLess(free.index("<h3><span data-l=\"vi\">Khách</span>"), free.index("Nhận khách tìm thuê qua hệ thống TrueNest"))
        note = re.search(r'<p data-l="vi" class="pn xs">(\* Phí .*?)</p>', free).group(1)
        self.assertEqual(re.sub(r"<!--/?n[^>]*-->", "", note), "* Phí 30% áp dụng trên hoa hồng thực nhận đối với khách "
                         "do TrueNest giới thiệu và chốt hợp đồng trong vòng 90 ngày.")
        self.assertIn("<!--n:fee_rate_pct-->", note)
        self.assertIn("<!--n:fee_window_days-->", note)
        note_en = re.search(r'<p data-l="en" class="pn xs">(\* A .*?)</p>', free).group(1)
        self.assertEqual(re.sub(r"<!--/?n[^>]*-->", "", note_en), "* A 30% fee applies to your actual commission for "
                         "clients TrueNest introduced who sign within 90 days.")
        self.assertNotIn("data-when", free)
        self.assertIn("Miễn phí trọn đời. Premium khi cần nhiều hơn.", idx)
        # 17: Ember keeps «Sắp ra mắt» but loses the sync sentence and the invited-only paragraph, both languages
        ember = idx[idx.index('id="kh"'):]
        ember = ember[:ember.index("</section>")]
        self.assertIn('class="soon"', ember)
        for gone in ("đồng bộ nhu cầu", "sync needs", 'class="soonp"', "chỉ mở cho môi giới được mời", "invited agents only"):
            self.assertNotIn(gone, ember)
        # 20: the phone-number question is gone from both FAQs
        for html in (idx, hd):
            self.assertNotIn("hiển thị số điện thoại của tôi", html)
            self.assertNotIn("show my phone number", html)
        # Khanh 07/12: bỏ câu «Giao diện thực tế... dữ liệu minh họa» (idx.057)
        self.assertEqual(idx.count('class="note xs"'), 0)
        self.assertNotIn("dữ liệu minh họa", idx)
        # 2: the renter button gets an arrow in both languages
        self.assertIn("Tôi đang tìm nhà thuê →", idx)
        self.assertIn("I'm looking for a rental →", idx)
        # C: Terms section 08 gets the shared-board subsection right before data retention
        self.assertLess(dk.index("Quyền sử dụng nội dung"), dk.index("Thời hạn lưu trữ dữ liệu"))   # Khanh 09/12 đổi tiêu đề dk.125 theo tos.vi.md
        self.assertNotIn("Kho tin cho thuê chung", dk)
        self.assertIn("Bạn vẫn là chủ sở hữu tin đăng và ảnh của mình.", dk)   # Khanh 09/12: nguyên đoạn quyền tin đăng của tos
        self.assertIn("trừ bản đã chia sẻ cho người khác trước đó. Danh mục chỉ hiển thị giá, ảnh,", dk)
        self.assertNotIn("TrueNest có toàn quyền sử dụng thông tin về các căn cho thuê", dk)
        self.assertLess(dk.index("Using your content"), dk.index("How long data is kept"))   # en theo tiêu đề tos.en (Khanh 09/12)
        # A.12 (Khanh 06/12 sửa lại): thẻ trang môi giới cá nhân bỏ câu Premium, dòng trong gói Premium giữ nguyên
        card = idx[idx.index('data-k="mkho"'):]
        card = card[:card.index("</button>")]
        self.assertIn("để khách tự tìm kiếm và đặt lịch trực tiếp với bạn.</span>", card)
        self.assertNotIn("Premium.", card)   # câu Premium cũ vẫn bỏ; Khanh 07/12: thêm huy hiệu «Premium» nhỏ ở tiêu đề thẻ
        self.assertEqual(card.count('<i class="hlt">Premium</i>'), 2)   # LANDFIX 11/12: chip Premium nam tren vien the, cung kieu .hlt cua goi Premium
        pre = idx[idx.index('id="plan-pre"'):]
        self.assertIn("Trang môi giới cá nhân mang tên bạn", pre[:pre.index('class="faq"')])   # nay nằm trong khối nổi bật
        self.assertIn("Your own personal agent page", pre[:pre.index('class="faq"')])
        # A.8 (Khanh 06/12 sửa lại): Bước 1 bỏ «để bạn kiểm tra», bản Anh bỏ «for you to check»
        self.assertIn("trong hệ thống quản lý của riêng bạn.</p>", idx)
        self.assertIn("in your own management system.</p>", idx)
        self.assertNotIn("để bạn kiểm tra", idx)
        self.assertNotIn("for you to check", idx)
        # Khanh 06/12: #mg-more bỏ nhãn nhóm đầu «Quản lý nguồn nhà cho thuê» / «Your homes», giữ nhãn thứ hai
        more = idx[idx.index('id="mg-more"'):]
        self.assertEqual(re.findall(r'<p class="mgh">', more), [])  # Khanh 07/12: bỏ cả nhãn nhóm thứ hai
        self.assertNotIn("Quản lý nguồn nhà cho thuê", idx)
        # LANDAUDIT 4 (Khanh 10/12): Dashboard thanh MOT muc trong nhom van hanh, khong con section rieng
        more_end = more[:more.index("</section>")]
        self.assertIn('data-k="dash"', more_end)
        self.assertIn('data-demo="dash"', more_end)
        self.assertIn("Toàn cảnh vận hành, trực quan trên một màn hình.", more_end)
        self.assertIn("Tổng quan hiệu suất", more_end)
        self.assertEqual(idx.count("<section class=\"stats\""), 5)  # 6 -> 5: bo section Dashboard rieng
        # Khanh 06/12: không còn chữ «Bản nháp» / «Draft» kiểu tài liệu chưa chính thức; «nháp» của tin môi giới giữ
        self.assertIn("Cập nhật · 06/12/2026", hd)
        self.assertIn("Updated · 6 Dec 2026", hd)
        self.assertIn("Áp dụng từ ngày <!--n:terms_effective_date-->06/12/2026<!--/n-->", dk)     # TERMSYNC 08/12
        for html in (idx, hd, dk):
            self.assertNotIn("Bản nháp", html)
            self.assertNotIn("Draft", html)
        self.assertIn("tin mới được giữ ở dạng nháp", dk)
        # Khanh 06/12: ghi chú * nghiêng cỡ nhỏ (lớp xs chung với ghi chú minh hoạ)
        self.assertEqual(free.count('class="pn xs"'), 4)        # * note + plan link, vi + en
        # Khanh 06/12: no fee block under the plans; the plan link sits at the end of both boxes
        plans = idx[idx.index('id="mg-plans"'):]
        plans = plans[:plans.index("</section>")]
        self.assertNotIn("Phí giới thiệu khách", plans)
        self.assertNotIn("Client referral fee", plans)
        self.assertNotIn('class="fee"', plans)
        self.assertEqual(plans.count('#goi">Xem chi tiết quyền lợi và giới hạn các gói</a>'), 2)
        self.assertIn('<p data-l="en" class="pn xs"><a href="TrueNest-dieu-khoan.html#goi">See plan benefits and limits</a></p></div>', free)
        self.assertIn('<p data-l="en" class="pn"><a href="TrueNest-dieu-khoan.html#goi">See plan benefits and limits</a></p></div></div>', plans)
        self.assertNotIn("Details below", plans)
        # Khanh 06/12: gói Premium — «Được báo khách mới trước» xuống cuối dưới nhãn «Khách từ TrueNest», tô nổi;
        # LANDFIX lan 4 (Khanh 11/12): tab Premium = 3 nhóm có tiêu đề, không còn khối cam «Chỉ có ở Premium»
        pre = idx[idx.index('id="plan-pre"'):idx.index('class="faq"')]
        self.assertNotIn('class="hlbox"', pre)
        self.assertNotIn("Chỉ có ở Premium", pre)
        self.assertNotIn('class="hl"', idx)
        self.assertIn('<span data-l="en">Priority over Free for renters from TrueNest</span>', pre)
        # Khanh 06/12 tối, trang khách thuê (A1–A6, A8, A9)
        kh = idx[idx.index('data-page="nguoi-thue"'):]
        for txt in ("môi giới có danh mục cho thuê phù hợp",
                    "Trải nghiệm tìm nhà dễ dàng, không phải bắt đầu lại từ đầu.",
                    "An effortless home search, without starting over.",
                    "Mô tả tiêu chí tìm nhà bằng ngôn ngữ của bạn.",
                    "in your own language.",
                    "Từ tiêu chí tìm kiếm đến lịch hẹn xem nhà — nhẹ nhàng và suôn sẻ hơn cùng"):
            self.assertIn(txt, kh)
        # LANDAUDIT 3 (Khanh 10/12): 7 buoc, danh so 1-7; khong con buoc nhap (Khanh duyet buoc 1 ngay 10/12)
        self.assertIn("Four steps to find the right home", kh)   # LANDFIX 11/12 (Khanh duyet): 7 buoc gop con 4
        kp = kh[kh.index('id="kh-path"'):]
        kp = kp[:kp.index("</section>")]
        self.assertEqual(re.findall(r'<span class="no">([^<]*)</span>', kp), [str(i) for i in range(1, 5)])
        self.assertEqual(kp.count('data-draft'), 0)
        self.assertNotIn("Sáu bước", kh)
        self.assertNotIn("Hình ảnh giao diện và tin nhắn thực tế từ bản thử nghiệm", kh)
        self.assertNotIn("Real screens and messages from the test build", kh)
        # A7 (Khanh duyệt 06/12): bước 3 — liên hệ chỉ tới môi giới của căn khách chọn, sau khi họ xác nhận giờ
        # A7 (Khanh duyệt 06/12), câu mới Khanh duyệt 11/12 khi gộp 7 bước còn 4: liên hệ chỉ tới môi giới của căn đã chọn, sau khi xác nhận giờ
        self.assertIn("Thông tin liên lạc của bạn chỉ được chia sẻ với môi giới của căn bạn chọn, sau khi họ xác nhận giờ xem.", kh)
        self.assertIn("Your contact details are shared only with the agent of the home you chose, after the time is confirmed.", kh)
        self.assertNotIn("số điện thoại của bạn chỉ được chia sẻ", kh)
        self.assertNotIn("Only now does the agent receive your number", kh)
        # B not done: the Free plan still says «tin mới mỗi giờ»
        self.assertIn("tin mới mỗi giờ", free)

    def test_stock_page_card_follows_the_real_page_06_12(self):
        """LANDING B 06/12: thẻ mẫu trang môi giới cá nhân chụp lại từ /m/ thật (v8/real_mk.py)."""
        js = LANDING / "src" / "js"
        demos = json.loads(re.match(r"window\.TN_DEMOS=(.*);\s*$", (js / "home-3.js").read_text(encoding="utf-8"), re.S).group(1))
        img = json.loads(re.match(r"window\.TN_IMG=(\{[^}]*\});", (js / "home-1.js").read_text(encoding="utf-8")).group(1))
        real = json.loads((ROOT / "ui/mock-landing-2026-11-29/v8/shots_mk/real.json").read_text(encoding="utf-8"))
        names = ["list", "detail", "saved", "back", "sheet"]
        for key, sfx, lang in (("mkho", "", "vi"), ("mkho-en", "-en", "en")):
            sc = demos[key]
            self.assertEqual([s["scr"] for s in sc["steps"]], ["mk-full%s" % sfx] + ["mk-%s%s" % (n, sfx) for n in names[1:]])   # LANDFIX 11/12: man dau la trang /m/ ca trang tu cuon
            # chạm đúng phần tử đã đo trên trang thật (dòng căn nổi bật đầu, Lưu căn, Danh sách, Căn đã lưu)
            self.assertEqual({("list" if s["scr"][3:].startswith("full") else (s["scr"][3:].replace(sfx, "", 1) if sfx else s["scr"][3:])): s["tap"] for s in sc["steps"] if "tap" in s},
                             real["%s-light" % lang]["taps"])
            for n in names:
                for t in ("", "-toi"):
                    self.assertTrue((LANDING / "static" / img["mk-%s%s%s.jpg" % (n, sfx, t)]).is_file())
            run = real["%s-light" % lang]["run"]
            self.assertEqual(run["groups"][0][0], "featured")                 # «Căn nổi bật» có mặt, tổng = số căn đầu trang
            self.assertEqual(sum(g[2] for g in run["groups"]), 22)
            price = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:tr|M)", run["row_text"]).group(1)   # LANDFIX 11/12: can noi bat la the cuon ngang, gia nam tren anh (khong con dong cuoi)
            self.assertIn(price, run["detail_text"])                           # chạm dòng nào mở đúng căn đó
        self.assertEqual(real["en-light"]["run"]["saved_open"], "Saved homes (1)")
        idx = self.html["index.html"]
        self.assertIn('<div class="dm" data-demo="mkho" data-l="vi"></div><div class="dm" data-demo="mkho-en" data-k="mkho" data-l="en"></div>', idx)
        engine = (js / "home-4.js").read_text(encoding="utf-8")
        self.assertIn("this.tab(this.sc.only ? 'app' : 'chat')", engine)      # phát lại không còn khung chat trống
        self.assertIn("if (self.sc.only) self.add(S[0], false);", engine)
        self.assertIn("(el.getAttribute('data-k') || el.getAttribute('data-demo')) === k", (js / "home-5.js").read_text(encoding="utf-8"))

    # ---- LANDFIX lan 2 (Khanh duyet nguyen van 11/12/2026) ----
    def test_premium_list_new_items_and_disclaimer_verbatim_11_12(self):
        idx = self.html["index.html"]
        vi = ["Dữ liệu thị trường: bản tin định kỳ về giá thuê theo quận và loại hình, cùng diễn biến cung cầu hằng tuần",
              "Tối ưu tin đăng theo thị trường: đề xuất mức giá và cách trình bày tin dựa trên dữ liệu thị trường khu vực"]
        en = ["Market insights: regular briefings on rents by district and property type, plus weekly supply and demand trends",
              "Market-based listing optimisation: pricing and presentation recommendations drawn from local market data"]
        for a, b in zip(vi, en):
            self.assertIn('<span><span data-l="vi">%s</span><span data-l="en">%s</span></span></li>' % (a, b), idx)
        self.assertNotIn("sắp có", idx.lower().split("tối ưu tin đăng theo thị trường")[1][:300])
        d_vi = "Các đề xuất chỉ mang tính tham khảo. TrueNest không cam kết tin đăng sẽ được khách lựa chọn hoặc căn hộ sẽ được cho thuê."
        d_en = "Recommendations are provided for reference only. TrueNest does not guarantee that a listing will be selected by renters or that a property will be let."
        self.assertIn('<p data-l="vi" class="pn xs">%s</p><p data-l="en" class="pn xs">%s</p>' % (d_vi, d_en), idx)
        # dong chu nho nam sau khoi «Chi co o Premium» cua goi Premium, truoc dong gia han dung thu
        self.assertLess(idx.index(vi[1]), idx.index(d_vi))   # dong tham khao nam sau nhom «Dữ liệu thị trường»
        self.assertLess(idx.index("Dashboard thống kê: doanh thu"), idx.index(vi[0]))

    def test_ember_four_steps_verbatim_from_approved_draft_11_12(self):
        md = (ROOT / "ui" / "landfix-2026-12-11" / "cau-nhap.md").read_text(encoding="utf-8")
        sub = md[md.index("### Tiêu đề phụ mới"):md.index("### Bốn bước gộp")]
        blk = md[md.index("### Bốn bước gộp"):md.index("## C.")]
        vals = re.findall(r"^- (vi|en)( \(câu\))?: (.*)$", blk, re.M)
        self.assertEqual(len(vals), 16)
        strip = lambda x: re.sub(r"<[^>]+>", "", x)
        sec = self.html["index.html"]
        sec = sec[sec.index('id="kh-path"'):]
        sec = sec[:sec.index("</section>")]
        self.assertEqual(sec.count('<li class="step"'), 4)
        for bad in ("Giai đoạn", "Stage ", "Seven steps", "Bảy bước"):
            self.assertNotIn(bad, sec)
        text = strip(re.sub(r"</(span|p|h2|h3)>", "\n", sec))
        for lang in ("vi", "en"):
            self.assertIn(re.search(r"- %s: (.*)" % lang, sub).group(1).strip(), text)
        for _lang, _suffix, val in vals:
            self.assertIn(val.strip(), text)
        js = LANDING / "src" / "js"
        demos = json.loads(re.match(r"window\.TN_DEMOS=(.*);\s*$", (js / "home-3.js").read_text(encoding="utf-8"), re.S).group(1))
        for suf in ("", "e"):
            for new, (a, b) in (("k23", ("k2", "k2l")), ("k45", ("k3", "k4")), ("k67", ("k5", "k6"))):
                self.assertEqual(demos[new + suf]["steps"], demos[a + suf]["steps"] + demos[b + suf]["steps"])
                self.assertIn('data-demo="%s%s"' % (new, suf), sec)

    def test_personal_page_card_scrolls_full_page_11_12(self):
        js = LANDING / "src" / "js"
        demos = json.loads(re.match(r"window\.TN_DEMOS=(.*);\s*$", (js / "home-3.js").read_text(encoding="utf-8"), re.S).group(1))
        img = json.loads(re.match(r"window\.TN_IMG=(\{[^}]*\});", (js / "home-1.js").read_text(encoding="utf-8")).group(1))
        for key, name in (("mkho", "mk-full"), ("mkho-en", "mk-full-en")):
            self.assertEqual(demos[key]["steps"][0]["scr"], name)
            self.assertGreaterEqual(demos[key]["steps"][0]["hold"], 13000)
            for t in ("", "-toi"):
                self.assertTrue((LANDING / "static" / img["%s%s.jpg" % (name, t)]).is_file())
        eng = (js / "home-4.js").read_text(encoding="utf-8")
        self.assertIn("if (mk && !RM) mkAuto(mk);", eng)            # prefers-reduced-motion: khong tu cuon
        self.assertIn("'wheel', 'touchstart', 'pointerdown'", eng)  # nguoi xem cham/cuon thi ngung tu cuon
        css = (LANDING / "src" / "site.css").read_text(encoding="utf-8")
        self.assertRegex(css, r"\.mkscroll\{[^}]*overflow-y:auto")

    def test_xbroker_card_mini_app_opens_on_the_post_screen_06_12(self):
        """LANDING C 06/12: «Mini app» của thẻ liên môi giới mở thẳng màn đăng yêu cầu thật (thẻ khách Lukas, v8/real_m5x.py)."""
        js = LANDING / "src" / "js"
        demos = json.loads(re.match(r"window\.TN_DEMOS=(.*);\s*$", (js / "home-3.js").read_text(encoding="utf-8"), re.S).group(1))
        img = json.loads(re.match(r"window\.TN_IMG=(\{[^}]*\});", (js / "home-1.js").read_text(encoding="utf-8")).group(1))
        taps = json.loads((ROOT / "ui/mock-landing-2026-11-29/v8/shots_m5x/taps.json").read_text(encoding="utf-8"))
        mini = demos["m5"]["mini"]
        self.assertEqual([s["scr"] for s in mini], ["m5x-post", "m5x-board", "m5x-picked", "m5x-open", "m5x-ha"])
        for s in mini[:3]:
            self.assertEqual(s["tap"], taps[s["scr"]])             # chạm đúng nút đo trên màn thật
        for n in ("m5x-post", "m5x-board", "m5x-picked", "m5x-open"):
            for t in ("", "-toi"):
                self.assertTrue((LANDING / "static" / img[n + t + ".jpg"]).is_file())
        self.assertIn('"m5x-post", "m5x-board", "m5x-picked", "m5x-open",', (js / "home-4.js").read_text(encoding="utf-8"))

    def test_numbers_marked_where_the_admin_sets_them(self):
        fields = {n: set(re.findall(r"<!--n:([a-z_]+)(?::en)?-->", h)) | set(re.findall(r'data-n="([a-z_]+)"', h))
                  for n, h in self.html.items()}
        base = {"premium_price_vnd", "trial_days", "fee_rate_pct", "fee_window_days", "listing_rate_free_per_hour",
                "listing_rate_premium_per_hour", "photo_daily_cap", "send_max_listings"}
        self.assertEqual(fields["index.html"], base)
        self.assertEqual(fields["TrueNest-hoi-dap.html"], base | {"debt_grace_days"})

    def test_other_numbers_are_printed_in_each_language(self):
        dist = _build({"premium_price_vnd": 1990000, "fee_rate_pct": 27.5, "photo_daily_cap": 1200})
        idx = (dist / "index.html").read_text(encoding="utf-8")
        hd = (dist / "TrueNest-hoi-dap.html").read_text(encoding="utf-8")
        self.assertIn('<span data-n="premium_price_vnd">1.990.000 ₫</span>', idx)
        self.assertIn("Phí <!--n:fee_rate_pct-->27,5<!--/n-->%", idx)
        self.assertIn("* A <!--n:fee_rate_pct:en-->27.5<!--/n-->% fee", idx)        # Free plan * note
        self.assertIn('<span data-n="premium_price_vnd" data-nl="en">1,990,000 ₫</span>', hd)
        self.assertIn("<!--n:photo_daily_cap-->1.200<!--/n--> ảnh", hd)

    def test_function_runs_only_for_pages(self):
        routes = json.loads((self.dist / "_routes.json").read_text(encoding="utf-8"))
        self.assertIn("/", routes["include"])
        self.assertIn("/TrueNest-hoi-dap", routes["include"])
        self.assertFalse(any("img" in r or "fonts" in r or "*" in r for r in routes["include"]))

    def test_function_env_takes_the_target(self):
        env = LANDING / "functions" / "_env.js"
        old = env.read_text(encoding="utf-8") if env.exists() else None
        try:
            self.assertEqual(LB.write_function_env("prod"), "https://app.truenest.vn")
            self.assertIn('API_BASE = "https://app.truenest.vn"', env.read_text(encoding="utf-8"))
            with self.assertRaises(LB.BuildError):
                LB.write_function_env("staging", "javascript:alert(1)")
        finally:
            if old is None:
                env.unlink()
            else:
                env.write_text(old, encoding="utf-8")


# ------------------------------------------------------------------------------- Pages Function rules (node) ----

@unittest.skipUnless(NODE, "node not installed")
class TestFunctionRules(unittest.TestCase):
    def test_python_and_js_print_numbers_alike(self):
        cases = [("premium_price_vnd", 149000), ("premium_price_vnd", 1990000), ("fee_rate_pct", 30),
                 ("fee_rate_pct", 27.5), ("fee_rate_pct", 12.25), ("photo_daily_cap", 500), ("photo_daily_cap", 1200),
                 ("trial_days", 14)]
        js = _node("import {fmtNumber} from './lib/logic.mjs'; const c=%s; console.log(JSON.stringify("
                   "c.map(([f,v])=>[fmtNumber(f,v,'vi'),fmtNumber(f,v,'en')])));" % json.dumps(cases))
        py = [[LB.fmt_number(f, v, "vi"), LB.fmt_number(f, v, "en")] for f, v in cases]
        self.assertEqual(js, py)
        self.assertEqual(py[1], ["1.990.000 ₫", "1,990,000 ₫"])
        self.assertEqual(py[3], ["27,5", "27.5"])

    def test_decisions(self):
        out = _node(r"""
import {plan, decide, commentNumber} from './lib/logic.mjs';
const bot = 'https://t.me/truenest_assistant_stagingbot';
const on = plan({groupgate: true, invite_link: 'https://t.me/+abcDEF_12', fee_waived: false, phase: 'open',
                 premium_price_vnd: 199000, fee_rate_pct: 25, bot_url: 'https://t.me/truenest_prod_bot'});
const off = plan({groupgate: false, invite_link: '', fee_waived: true});
const bad = plan({groupgate: true, invite_link: 'javascript:alert(1)', premium_price_vnd: '199000',
                  photo_daily_cap: -1, send_max_listings: 4.5, phase: 'x', fee_rate_pct: 300});
console.log(JSON.stringify({
  onJoin: decide(on, {'data-gg-join': ''}), onNolink: decide(on, {'data-gg-nolink': ''}),
  onBot: decide(on, {'data-bot': bot}), onWhen: decide(on, {'data-when': 'fee_waived'}),
  onHtml: decide(on, {tag: 'html'}), onPrice: decide(on, {'data-n': 'premium_price_vnd', 'data-nl': 'en'}),
  onFee: commentNumber(on, 'n:fee_rate_pct'), onUnknown: commentNumber(on, 'n:trial_days'),
  offBot: decide(off, {'data-bot': bot}), offBlock: decide(off, {'data-gg-block': ''}),
  offJoin: decide(off, {'data-gg-join': ''}), offWhen: decide(off, {'data-when': 'fee_waived'}),
  badJoin: decide(bad, {'data-gg-join': ''}), badNums: bad.nums, badPhase: bad.phase, badWhen: decide(bad, {'data-when': 'fee_waived'}),
  none: plan(null), notObj: plan('x')
}));""")
        self.assertEqual(out["onJoin"], {"setAttr": {"href": "https://t.me/+abcDEF_12"}, "removeAttr": ["hidden"]})
        self.assertEqual(out["onNolink"], {"setAttr": {"hidden": ""}})
        self.assertEqual(out["onBot"], {"setAttr": {"data-bot": "https://t.me/truenest_prod_bot"}})   # gate on: href stays
        self.assertEqual(out["onWhen"], {"remove": True})
        self.assertEqual(out["onHtml"], {"setAttr": {"data-phase": "open"}})
        self.assertEqual(out["onPrice"], {"text": "199,000 ₫"})
        self.assertEqual((out["onFee"], out["onUnknown"]), ("25", None))
        self.assertEqual(out["offBot"], {"setAttr": {"data-bot": BOT, "href": BOT}})
        self.assertEqual(out["offBlock"], {"setAttr": {"hidden": ""}})
        self.assertEqual(out["offJoin"], {})
        self.assertEqual(out["offWhen"], {"removeAttr": ["hidden"]})
        self.assertEqual(out["badJoin"], {})                     # a bad invite link is never used
        self.assertEqual(out["badNums"], {})                     # malformed numbers keep the printed ones
        self.assertIsNone(out["badPhase"])
        self.assertEqual(out["badWhen"], {})                     # no fee_waived in the answer: page as built
        self.assertIsNone(out["none"])
        self.assertIsNone(out["notObj"])

    def test_og_in_english_only_with_lang_en(self):
        # coordinator 06/12: ?lang=en -> English og (image og-landing-en.jpg); no lang -> Vietnamese og as built
        out = _node(r"""
import {langOf, ogContent} from './lib/logic.mjs';
console.log(JSON.stringify({
  en: langOf('https://truenest.vn/?lang=en'), vi: langOf('https://truenest.vn/'), other: langOf('https://truenest.vn/?lang=fr'),
  bad: langOf('not a url'), swap: ogContent('en', {tag: 'meta', 'data-en': 'https://truenest.vn/og-landing-en.jpg'}),
  viSwap: ogContent('vi', {tag: 'meta', 'data-en': 'x'}), empty: ogContent('en', {tag: 'meta', 'data-en': ''})
}));""")
        self.assertEqual((out["en"], out["vi"], out["other"], out["bad"]), ("en", "vi", "vi", "vi"))
        self.assertEqual(out["swap"], "https://truenest.vn/og-landing-en.jpg")
        self.assertIsNone(out["viSwap"])
        self.assertIsNone(out["empty"])

    def test_cached_numbers_age_from_fetch_time(self):
        # LANDINGCACHE (Khanh 06/12): measured 63.6-72.7 s because a Cache API copy 59 s old got a new 60 s in the
        # isolate. The isolate's clock now starts when the copy was fetched, so the total age stays under 60 s.
        out = _node(r"""
import {memoAt, memoFresh} from './lib/logic.mjs';
const now = 1000000;
const old = {at: memoAt(String(now - 59000), now, 60), cfg: 1};
console.log(JSON.stringify({
  stamped: memoAt(String(now - 59000), now, 60), missing: memoAt(null, now, 60), junk: memoAt('abc', now, 60),
  future: memoAt(String(now + 5000), now, 60), empty: memoAt('', now, 60),
  oldNow: memoFresh(old, now, 60), oldLater: memoFresh(old, now + 1500, 60),
  fresh: memoFresh({at: now - 10000}, now, 60), none: memoFresh(null, now, 60),
  unstampedKept: memoFresh({at: memoAt(null, now, 60)}, now, 60)
}));""")
        self.assertEqual(out["stamped"], 1000000 - 59000)
        for k in ("missing", "junk", "future", "empty"):
            self.assertEqual(out[k], 1000000 - 60000, k)
        self.assertTrue(out["oldNow"])
        self.assertFalse(out["oldLater"])          # 59 s + 1.5 s > 60 s: fetch again, not another 60 s
        self.assertTrue(out["fresh"])
        self.assertFalse(out["none"])
        self.assertFalse(out["unstampedKept"])     # an old copy without a stamp is used once, never kept

    def test_middleware_stamps_and_reads_fetch_time(self):
        src = (ROOT / "landing" / "functions" / "_middleware.js").read_text(encoding="utf-8")
        self.assertIn("[STAMP_HEADER]: String(now)", src)                        # fresh copy carries its fetch time
        self.assertIn("memoAt(hit.headers.get(STAMP_HEADER), now, FRESH_S)", src)   # a hit keeps that time
        self.assertNotIn("memo = { at: now, cfg }; return cfg; }", src)           # the old bug: clock reset on a hit
        self.assertIn("memoFresh(memo, now, FRESH_S)", src)


# ------------------------------------------------------------------------- admin texts (approved 06/12) ----

@unittest.skipUnless(NODE, "node not installed")
class TestAdminTermsTexts(unittest.TestCase):
    def test_confirm_and_pending_note_word_for_word(self):
        src = (ROOT / "webapp" / "static" / "v3" / "pages-admin3.js").read_text(encoding="utf-8")
        parts = [re.search(r"\n  function %s\(.*?\n  }\n" % name, src, re.S).group(0)
                 for name in ("fmtVal", "termsPendingNote", "termsAsk")]
        script = ("var nf = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 2 });\n" + "".join(parts) + r"""
var terms = {money_keys: ['PREMIUM_PRICE_VND', 'TRUENEST_FEE_RATE', 'TRUENEST_FEE_WINDOW_DAYS', 'DEBT_GRACE_DAYS'],
             delay_days: 7, next_effective_text: '15/12', pending: null};
var waiting = Object.assign({}, terms, {pending: {effective_text: '14/12', changes_text: 'phí giới thiệu khách 30% → 25% hoa hồng'}});
var fee = {key: 'TRUENEST_FEE_RATE', label_vi: 'Phí khách TrueNest', type: 'float', unit_vi: '%', scale: 100, value: 0.3};
var photo = {key: 'PHOTO_DAILY_CAP', label_vi: 'Ảnh tối đa mỗi ngày', type: 'int', unit_vi: 'ảnh/ngày', value: 500};
console.log(JSON.stringify({ask: termsAsk(fee, 0.25, terms), keep: termsAsk(fee, 0.3, waiting), photo: termsAsk(photo, 300, terms),
  none: termsAsk(fee, 0.25, null), note: termsPendingNote(waiting), nonote: termsPendingNote(terms)}));
""")
        res = subprocess.run([NODE, "-e", script], capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(res.returncode, 0, res.stderr)
        out = json.loads(res.stdout.strip().splitlines()[-1])
        self.assertEqual(out["ask"], "Đổi Phí khách TrueNest từ 30% thành 25%? Số mới áp dụng từ 15/12 (sau 7 ngày) và "
                                     "môi giới được báo để đồng ý lại.")
        self.assertEqual(out["keep"], "Giữ Phí khách TrueNest ở 30%? Thay đổi đang chờ cho mục này sẽ bị hủy.")
        self.assertEqual(out["note"], "Thay đổi từ 14/12: phí giới thiệu khách 30% → 25% hoa hồng. Chưa áp dụng: Điều "
                                      "khoản, landing, bot và cách tính phí vẫn theo số cũ tới ngày đó.")
        self.assertEqual(out["nonote"], "")
        self.assertIsNone(out["photo"])         # operating limits change freely
        self.assertIsNone(out["none"])


def test_demo_bot_button_says_turn_off_this_notification_06_12():
    # Khanh 06/12: nút bot «Tắt loại này» đổi thành «Tắt thông báo này» ở mọi nơi
    from pathlib import Path
    js = "".join((Path(__file__).resolve().parents[1] / "landing" / "src" / "js" / f).read_text(encoding="utf-8")
                 for f in ("home-1.js", "home-2.js", "home-3.js"))
    assert "Tắt loại này" not in js
    assert js.count("Tắt thông báo này") >= 3


def test_khanh_approved_en_step3_and_client_view_tab_06_12():
    # Khanh duyệt nguyên văn 06/12: bản Anh bước 3 trang khách thuê (A7) + nhãn tab bản Anh thẻ B
    import json, re
    from pathlib import Path
    src = Path(__file__).resolve().parents[1] / "landing" / "src"
    en = json.loads((src / "strings.json").read_text(encoding="utf-8"))["idx.147"]["en"]
    assert re.sub(r"<[^>]+>", "", en) == (   # 11/12: cau buoc 3 moi (4 buoc) Khanh duyet
        "Choose a day and part of the day for the whole list; the agent confirms the exact time and Ember tells you as soon as it is confirmed. "
        "Your contact details are shared only with the agent of the home you chose, after the time is confirmed. "
        "Ember reminds you and suggests questions to ask before you pay a deposit.")
    demos = (src / "js" / "home-3.js").read_text(encoding="utf-8")
    # Khanh 07/12: tên tab en «Client view» -> «Personal agent page» -> «My personal agent page» (khớp i18n-en.js)
    assert '"only": "My personal agent page"' in demos and demos.count('"tab": "My personal agent page"') == 5
    assert "Client view" not in demos


def test_renter_demo_stock_row_follows_app_text_06_12():
    # chữ app mới (renter_text edit_stock_title, nhánh khocan-rename-0612): «{n} căn khớp trong Danh mục»
    from pathlib import Path
    js = (Path(__file__).resolve().parents[1] / "landing" / "src" / "js" / "home-4.js").read_text(encoding="utf-8")
    assert "'5 căn khớp trong Danh mục'" in js and "trong Kho" not in js


def test_plan_table_minimal_e_khanh_06_12():
    # Khanh 06/12 (cách tối thiểu): giữ khung bảng gói, thay đúng 5 câu; Dashboard thống kê sang Premium
    import re
    html = (_build() / "index.html").read_text(encoding="utf-8")
    free = html[html.index('id="plan-free"'):html.index('id="plan-pre"')]
    pre = html[html.index('id="plan-pre"'):html.index('class="faq"')]
    for s in ("Lịch xem, nhắc trước giờ xem, ghi giao dịch và hoa hồng",
              "Báo ngay khi khách đặt lịch xem, bản tin việc mỗi sáng",
              "Liên môi giới: nhận yêu cầu không giới hạn, đăng yêu cầu 3 lần"):
        assert s in free, s
    for s in ("Liên môi giới: đăng yêu cầu không giới hạn",
              "Dashboard thống kê: doanh thu, hoa hồng, xu hướng theo tháng"):
        assert s in pre, s
    assert "Dashboard" not in re.sub(r"<[^>]+>", "", free)          # Dashboard chỉ còn ở Premium
    assert "3 lần nhận yêu cầu" not in free and "Bản tin việc trong ngày" not in free
    # Khanh 06/12 duyệt nguyên văn 5 câu bản Anh
    free_en = ("Viewings, reminders before each viewing, deal and commission log",
               "Instant alert when a client books a viewing, a morning task briefing",
               "Cross-agent requests: receive unlimited, post 3")
    for s in free_en:
        assert '<span data-l="en">%s</span>' % s in free, s
    for s in ("Cross-agent requests: post unlimited", "Statistics Dashboard: revenue, commission, monthly trends"):
        assert '<span data-l="en">%s</span>' % s in pre, s


def test_plan_tabs_grouped_option_a_khanh_11_12():
    # LANDFIX lan 4 (Khanh duyệt phương án A 11/12): hai tab gói chia nhóm có tiêu đề, icon nét, 2 cột từ 900px, chỉ token màu
    import re
    from pathlib import Path
    css = (Path(__file__).resolve().parents[1] / "landing" / "src" / "site.css").read_text(encoding="utf-8")
    rules = {}
    for m in re.finditer(r'\.plan (\.g|\.ic|\.grp)\{([^}]*)\}', css):
        rules.setdefault(m.group(1).strip(), m.group(2))
    assert "background:var(--b-surface)" in rules[".g"] and "border:1px solid var(--b-line)" in rules[".g"]
    assert "stroke:currentColor" in re.search(r'\.plan \.ic svg\{([^}]*)\}', css).group(1)
    assert "grid-template-columns:1.1fr 1fr" in css
    for body in rules.values():
        assert not re.search(r"#[0-9a-fA-F]{3,6}\b", body), body
    html = (_build() / "index.html").read_text(encoding="utf-8")
    panels = {"plan-free": html[html.index('id="plan-free"'):html.index('id="plan-pre"')],
              "plan-pre": html[html.index('id="plan-pre"'):html.index('class="faq"')]}
    titles = lambda panel: re.findall(r'<h3><span data-l="vi">(.*?)</span><span data-l="en">(.*?)</span></h3>', panel)
    # hai tieu de moi Khanh duyet nguyen van; «Khách» / «Clients» la cau co san
    assert titles(panels["plan-free"]) == [("Khách", "Clients"), ("Vận hành", "Operations")]
    assert titles(panels["plan-pre"]) == [("Khách", "Clients"), ("Vận hành", "Operations"), ("Dữ liệu thị trường", "Market data")]
    for pid, panel in panels.items():
        assert 'class="hlbox"' not in panel, pid
        assert panel.count('class="grp"') == 1, pid
        assert panel.count('<i class="ic">') == panel.count("<li ") and panel.count("<svg") == panel.count("<li "), pid
    pre = panels["plan-pre"]
    sec = lambda name: pre[pre.index('<h3><span data-l="vi">%s</span>' % name):]
    ops = sec("Vận hành"); ops = ops[:ops.index("</ul>")]
    data = sec("Dữ liệu thị trường"); data = data[:data.index("</ul>")]
    assert [re.sub(r"<!--[^>]*-->", "", x) for x in re.findall(r'<li [^>]*>.*?<span data-l="vi">(.*?)</span>', ops)] == [
        "Tối đa 30 tin mới mỗi giờ", "Liên môi giới: đăng yêu cầu không giới hạn"]
    assert len(re.findall(r"<li ", data)) == 3 and "Dashboard thống kê" in data.split("Dữ liệu thị trường: bản tin")[0]


def test_fee_only_for_truenest_clients_khanh_06_12():
    # Khanh 06/12 duyệt nguyên văn (consentcopy): phí chỉ tính khách giao dịch qua hệ thống, không tính khách riêng của MG
    import re
    out = _build()
    page = lambda n: re.sub(r"<!--[^>]*-->", "", (out / n).read_text(encoding="utf-8"))
    dk, hd, idx = page("TrueNest-dieu-khoan.html"), page("TrueNest-hoi-dap.html"), page("index.html")
    for s in ("«Khách TrueNest» là khách giao dịch với anh/chị thông qua hệ thống TrueNest, tức khách do TrueNest giới thiệu. "
              "Khách anh/chị tự đưa vào hệ thống không phải khách TrueNest.",
              "«Ngày giới thiệu» là ngày đầu tiên hệ thống TrueNest chuyển liên hệ của khách cho anh/chị.",
              "Khách anh/chị tự đưa vào hệ thống mà TrueNest chưa chuyển liên hệ cho anh/chị không bị tính phí.",
              "Phí giới thiệu khách (30% hoa hồng) chỉ áp dụng cho khách giao dịch với anh/chị thông qua hệ thống TrueNest, "
              "ở mọi gói, kể cả Premium; khách anh/chị tự đưa vào hệ thống mà TrueNest chưa chuyển liên hệ cho anh/chị không bị tính phí.",
              "Clients you add to the system yourself, whose contact TrueNest has not passed to you, carry no fee."):
        assert s in dk, s
    assert dk.index("90 ngày thì không tính phí.") < dk.index("Khách anh/chị tự đưa vào hệ thống mà TrueNest chưa chuyển liên hệ cho anh/chị không bị tính phí.")
    assert "khách tìm đến môi giới qua hệ thống TrueNest" not in dk and "đưa khách tới anh/chị" not in dk
    assert ("Không. Phí giới thiệu khách áp dụng cho mọi gói, kể cả Premium, nhưng chỉ với khách giao dịch với bạn "
            "thông qua hệ thống TrueNest.") in hd
    assert ("Không. Phí giới thiệu chỉ áp dụng cho khách giao dịch với bạn thông qua hệ thống TrueNest. Khách của cá nhân "
            "bạn, kể cả khi bạn quản lý họ trong TrueNest, không bị tính phí.") in idx
    assert "Your own clients, even when you manage them in TrueNest, carry no fee." in idx


def test_fee_terms_intro_has_no_fixed_version_khanh_06_12():
    # Khanh 06/12: bỏ số phiên bản cố định ở câu dẫn điều khoản phí (phiên bản phí đổi theo FEEVERSION)
    dk = (_build() / "TrueNest-dieu-khoan.html").read_text(encoding="utf-8")
    assert "Dưới đây là nguyên văn điều khoản phí mà môi giới đã đồng ý trong mini app (Cài đặt › Điều khoản).</" in dk
    assert "Below is the word-for-word text of the fee terms agents accept in the mini app (Settings › Terms).</" in dk
    assert "2026-12-01" not in dk


def test_landfix_premium_card_matches_landing_and_detail_is_real_shot_07_12():
    # Khanh 07/12: the Premium trong app co dong Dashboard nhu landing; m1-detail/m2-detail la anh chup that
    from db import brokers
    prem = [c for c in brokers.plan_cards() if c["tier"] == "premium"][0]
    assert "Dashboard thống kê: doanh thu, hoa hồng, xu hướng theo tháng" in prem["benefits_vi"]
    free = [c for c in brokers.plan_cards() if c["tier"] == "free"][0]
    assert not any("Dashboard" in b for b in free["benefits_vi"])
    js = (ROOT / "landing" / "src" / "js" / "home-4.js").read_text(encoding="utf-8") if "ROOT" in globals() else ""
    if js:
        assert "LSCR['m1-detail'] = function () { return shot2('mg-listings-detail'); }" in js
        assert "Khách hợp với căn này" not in js


def test_truenest_owns_miniapp_copy_khanh_07_12():
    # Khanh 07/12: mini app la cua TrueNest, Daisy chi la tro ly AI (idx.002, hd.017 duyet nguyen van)
    out = _build()
    idx = (out / "index.html").read_text(encoding="utf-8")
    hd = (out / "TrueNest-hoi-dap.html").read_text(encoding="utf-8")
    bot = '<i class="bot-i" aria-hidden="true"></i>'
    # Khanh 12/12 (huong A, popup): idx.002 mo bang TrueNest la nen tang, Daisy cho MG + Ember cho nguoi thue; idx.202 la dong nhan tren tieu de
    assert ("TrueNest là nền tảng cho thuê nhà tại Đà Nẵng, gồm hai trợ lý: Daisy cho môi giới và Ember cho người đi thuê "
            "(Ember sắp ra mắt). " + bot + "Daisy là trợ lý AI trên Telegram giúp công việc của bạn chuyên nghiệp hơn "
            "mỗi ngày.</") in idx
    assert ("TrueNest is a rental platform in Da Nang with two assistants: Daisy for rental agents and Ember for renters "
            "(Ember is coming soon). " + bot + "Daisy is an AI assistant on Telegram that makes your work more professional "
            "every day.</") in idx
    assert "TrueNest · nền tảng cho thuê nhà tại Đà Nẵng" in idx and "TrueNest · a rental platform in Da Nang" in idx
    assert "Sắp xếp tin đăng, khớp nhu cầu khách thuê" not in idx
    assert "Bạn chỉ cần Telegram. Mini app TrueNest mở ngay trong Telegram, không cần cài thêm ứng dụng nào." in hd
    assert "Just Telegram. The TrueNest mini app opens inside Telegram; nothing else to install." in hd
    assert "Mini app của Daisy" not in hd


# ------------------------------------------------------------------------------------------ TERMSYNC 08/12 ----

def test_termsync_terms_page_prints_server_numbers_and_the_waiting_change_08_12():
    numbers = {"premium_price_vnd": 199000, "fee_rate_pct": 25, "fee_window_days": 60, "debt_grace_days": 10,
               "terms_effective_date": "14/12/2026", "terms_pending_date": "21/12",
               "terms_pending_changes": "phí giới thiệu khách 25% → 20% hoa hồng",
               "terms_pending_changes_en": "client introduction fee 25% → 20% of commission"}
    html = (_build(numbers) / "TrueNest-dieu-khoan.html").read_text(encoding="utf-8")
    assert "<!--n:premium_price_vnd-->199.000 ₫<!--/n-->" in html and "<!--n:premium_price_vnd:en-->199,000 ₫<!--/n-->" in html
    assert "<!--n:fee_rate_pct-->25<!--/n-->% hoa hồng" in html and "<!--n:fee_window_days-->60<!--/n--> ngày" in html
    assert "Áp dụng từ ngày <!--n:terms_effective_date-->14/12/2026<!--/n-->" in html
    assert ("Thay đổi từ <!--n:terms_pending_date-->21/12<!--/n-->: <!--n:terms_pending_changes-->"
            "phí giới thiệu khách 25% → 20% hoa hồng<!--/n-->") in html
    assert "<!--n:terms_pending_changes:en-->client introduction fee 25% → 20% of commission<!--/n-->" in html


@unittest.skipUnless(NODE, "node not installed")
def test_termsync_function_rules_08_12():
    out = _node("""
import { plan, decide, commentNumber } from './lib/logic.mjs';
const cfg = { premium_price_vnd: 299000, fee_rate_pct: 30, fee_window_days: 90, debt_grace_days: 7,
  terms_effective_date: '14/12/2026', terms_pending_date: '21/12', terms_pending_changes: 'a → b', terms_pending_changes_en: 'c → d' };
const p = plan(cfg), q = plan(Object.assign({}, cfg, { terms_pending_date: '', terms_pending_changes: '' }));
console.log(JSON.stringify({
  price: commentNumber(p, 'n:premium_price_vnd'), eff: commentNumber(p, 'n:terms_effective_date'),
  chVi: commentNumber(p, 'n:terms_pending_changes'), chEn: commentNumber(p, 'n:terms_pending_changes:en'),
  show: decide(p, { tag: 'p', 'data-terms-pending': '' }).removeAttr, keep: decide(q, { tag: 'p', 'data-terms-pending': '' }).removeAttr,
  missing: commentNumber(plan({ premium_price_vnd: 1 }), 'n:terms_effective_date') }));
""")
    assert out == {"price": "299.000 ₫", "eff": "14/12/2026", "chVi": "a → b", "chEn": "c → d",
                   "show": ["hidden"], "missing": None}
