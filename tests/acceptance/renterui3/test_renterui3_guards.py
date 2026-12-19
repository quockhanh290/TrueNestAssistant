"""RENTERUI3 guards (Opus round 0, 09/11/2026). Rule R21: Codex must not edit this file.

NOT xfail: these hold on today's code (RENTERUI2 pre-gate, RUI2_REF) and must stay green after RENTERUI3. Each one is
proven able to fail by a mutation in MUTATIONS.md (G1, R5), not by a red run today.
"""
import re
import subprocess

import pytest

from rui3_harness import (BAR_BTN, COMPARE, FIT, MOCK_ONLY, ROOT, RUI2_REF, active, changed_since, fill, open_compare,
                          ref_source, serve_ref, text_of)
from rui3_harness import app, phone, rw  # noqa: F401  (fixtures)

# Lane 3 may change only these files (spec section 2). Tests and the spec are round-0 files.
LANE3 = {"webapp/static/v2/pages-offers.js", "webapp/static/v2/offers.css", "webapp/static/v2/renter.css",
         "webapp/static/v2/ui2.js", "renter/renter_text.py", "_spec_renterui3.md"}


def test_owner_compare_keeps_one_bottom_button_book_n_that_sends_the_picks(app, rw, phone):
    """Owner 09/11: ONE bottom button 'Book viewings for N homes' on Compare (no Shortlist / Contact pair of the mock).
    Tap: POST /shortlist with the picked keys only, then the schedule page (main pages-offers.js confirmContact)."""
    rid, page, p = open_compare(app, rw, phone)
    texts = page["texts"]
    keys = [h["key"] for h in active(page) if h["selectable"]][:2]
    assert len(keys) == 2, "control: two selectable homes"
    assert p.visible(BAR_BTN) == [], "no bottom button before a pick"
    for key in keys:
        p.tap(f"{COMPARE} [data-select-home='{key}']")
    shown = p.visible(BAR_BTN)
    assert len(shown) == 1, ("exactly one bottom button", len(shown))
    label = p.page.locator(BAR_BTN).nth(shown[0]).inner_text().strip()
    assert label == fill(texts["btn_schedule_n"], n=2), label
    for other in ("offer_shortlist", "offer_shortlisted", "offer_confirm_send"):
        assert texts.get(other, "\0") not in label, other
    p.page.locator(BAR_BTN).nth(shown[0]).click()
    p.page.wait_for_url(re.compile(r".*/schedule/.*"), timeout=4000)
    assert p.posts and sorted(p.posts[-1]["keys"]) == sorted(keys) and set(p.posts[-1]) == {"keys"}, p.posts


def _grab(p, rid, selector, tail=""):
    p.open(rid, tail=tail, wait=False)
    p.wait(selector)
    p.page.wait_for_load_state("networkidle")
    return p.page.locator(selector).first.evaluate("el => el.outerHTML")


def test_r25_offers_list_view_and_home_detail_are_identical_to_renterui2(app, rw, phone):
    """Lane 3 owns the compare view only: the list view and the in-app detail keep RENTERUI2's markup."""
    rid, _, _ = rw.scene()
    from rui3_harness import page_of
    key = page_of(app, rid)["homes"][0]["key"]
    hook = serve_ref(RUI2_REF, "pages-offers.js")
    p = phone(hook=hook)
    old_list = _grab(p, rid, "[data-view='list']")
    old_home = _grab(p, rid, "[data-home-page]", tail="/home/" + key)
    hook.state["on"] = False
    new_list = _grab(p, rid, "[data-view='list']")
    new_home = _grab(p, rid, "[data-home-page]", tail="/home/" + key)
    assert "data-offer-card" in old_list and "data-price" in old_home, "control: RENTERUI2 drew the B list and detail"
    # MOCKB 15/11: the list view was deliberately redrawn in mau B (rank badge, icons, chips, bigger photo), so the markup
    # is no longer byte-identical. Meaning kept: nothing the renter could read before is gone - every text chunk of the
    # RENTERUI2 list (price, title, rooms, area, broker, fit, state) is still on the new list.
    def chunks(html):
        return [c.strip() for c in re.findall(r">([^<>]+)<", html) if c.strip()]
    lost = [c for c in chunks(old_list) if c not in chunks(new_list)]
    assert lost == [], f"the Offers list lost text: {lost}"
    assert new_home == old_home, "the home detail changed"


def test_p5_compare_shows_no_mock_only_data(app, rw, phone):
    rid, page, p = open_compare(app, rw, phone)
    body = text_of(p, COMPARE)
    fits = [h["fit_text"] for h in page["homes"]]
    for word in MOCK_ONLY + ("Shortlist 2", "Contact 2", "Liên hệ 2", "Free 7 Nov", "Trống 7/11"):
        assert word not in body, word
    for hit in FIT.findall(body):
        assert any(hit.replace(" ", "") in f.replace(" ", "") for f in fits), hit


def test_lane3_touches_only_its_files():
    branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=str(ROOT), capture_output=True,
                            text=True).stdout.strip()
    if branch != "renterui3":
        pytest.skip("lane 3 file guard only applies on the renterui3 branch (landed on main 7e42500)")
    out = subprocess.run(["git", "merge-base", "HEAD", "main"], cwd=str(ROOT), capture_output=True, text=True)
    base = out.stdout.strip()
    assert base, "no merge-base with main"
    changed = [f for f in changed_since(base) if not f.startswith("tests/")]
    assert [f for f in changed if f not in LANE3] == [], changed


def test_renter_text_only_gains_lines_since_renterui2():
    removed = _tx4_bad_removed_lines(ROOT, RUI2_REF)
    # MOCKB 15/11: new keys were added inside existing physical lines (the kinds list and the per-language dict lines of
    # SCHEDULE: "schedule_hours_picked"), so those lines "changed". Meaning kept (no text lost): a changed line is fine
    # when every word of the old line is still, in order, in some line of the current file (pure insertion).
    # 17/11 f8601e8f (Khanh): display spelling Huỷ->Hủy, Xoá->Xóa. Same words, so normalise both sides before comparing.
    def spell(line):
        return line.replace("Huỷ", "Hủy").replace("huỷ", "hủy").replace("Xoá", "Xóa").replace("xoá", "xóa")

    now = [spell(line) for line in (ROOT / "renter" / "renter_text.py").read_text(encoding="utf-8").splitlines()]

    def inserted_only(old):
        words = old.split()
        for line in now:
            it = iter(line.split())
            if all(w in it for w in words):
                return True
        return False
    removed = [line for line in removed if not inserted_only(spell(line))]
    # Approved changes that move or extend an old line (no existing renter text value lost or reworded). Exact old lines only:
    # - 380a5ece UXFIX 21/11: new key edit_locked_sent appended on the en line whose value was already rewritten broker->agent
    #   by TEXTFIX4 cdefb011 (Khanh 11/11, exception in tx4_guard), so the same-line-shape rule of tx4_guard no longer matches.
    # - fa73ae97 FINAL345 (29/11): code line of the F17 sentence builder, template.format(**slots) replaces the table lookup.
    # - 6af238e0 RETESTFIX 22/11: new pair hub_today_review(_sub) in zh/ko, the old line was re-flowed (hub_today_keep to its own line).
    approved_since_renterui3 = (
        '"edit_locked_chosen": "This request is locked after choosing a broker.",',
        "return with_pronoun(BROKER_VIEWING_TEXT[kind].format(**slots), broker_id)",
        '"hub_today_debrief_sub": "为每套房留下简短备注", "hub_today_keep": "保留这些房源？",',
        '"hub_today_debrief_sub": "각 매물에 짧은 메모를 남겨 주세요", "hub_today_keep": "이 매물을 보관할까요?",',
        # - KHOCAN2 ea4fb264 + a468437e (06/12, Khanh rà bảng review-06-12/khocan2-cau-chu.md): «kho» -> «danh mục» in the
        #   renter's words; keys unchanged, only the word in the value.
        '"kho_page_title": "Kho TrueNest", "kho_title": "Căn khớp yêu cầu của [[you]]",',
        '"kho_incomplete_heading": "Tin chưa đầy đủ thông tin", "kho_loading": "Đang tìm trong kho TrueNest…",',
        '"kho_empty_body": "Kho TrueNest chưa có căn hợp ngân sách, khu vực và số phòng ngủ của [[you]]. Nới ngân sách hoặc thêm khu vực thường cho nhiều căn hơn.",',
        '"kho_error_title": "Không tải được kho", "kho_error_body": "Kết nối mạng đang không ổn định. Yêu cầu của [[you]] vẫn còn nguyên.",',
        '"price_above": "Cao hơn giá phổ biến của khu {x}%", "btn_kho": "Xem căn trong kho",',
        '"notice_no_offer_stock": "Chưa có môi giới nào gửi đề xuất. Kho TrueNest đã có sẵn các căn khớp yêu cầu của [[you]].",',
        '"hub_row_kho": "Kho TrueNest", "hub_row_privacy": "Riêng tư & hồ sơ",',
        '"hub_today_kho_sub": "Xem trong kho TrueNest", "hub_count_homes": "{n} căn",',
    )
    removed = [line for line in removed if line.strip() not in approved_since_renterui3]
    assert removed == [], ("renter_text.py: lines removed or changed", removed[:5])


def test_compare_files_have_no_hex_or_rgba_colours():
    """CLAUDE.md A1: colours only through tokens (pages-offers.js and offers.css hold the compare view)."""
    from rui3_harness import V2
    hexes = re.compile(r"""(?<![\w&/#])(?<!href=["'])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![\w-])(?!\s*[{.\[>])""")
    for name in ("pages-offers.js", "offers.css"):
        text = (V2 / name).read_text(encoding="utf-8")
        assert not hexes.search(text), (name, hexes.search(text).group(0))
        assert not re.search(r"\b(?:rgba?|hsla?)\(", text), name


def test_control_ref_is_the_renterui2_code():
    """The base RUI2_REF must exist and carry the RENTERUI2 B list (else the identity guard compares nothing)."""
    assert "data-offer-card" in ref_source(RUI2_REF, "webapp/static/v2/pages-offers.js")


def _tx4_bad_removed_lines(root, ref):
    """TEXTFIX4 gate 1 (11/11): Khanh allowed TEXTFIX4 to overwrite the English value of its TABLE keys; every other
    removed or changed line of renter_text.py stays red (tests/acceptance/textfix4/tx4_guard.py)."""
    import importlib.util
    from pathlib import Path
    path = Path(__file__).resolve().parents[1] / "textfix4" / "tx4_guard.py"
    spec = importlib.util.spec_from_file_location("tx4_guard_for_" + Path(__file__).stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.bad_removed_lines(root, ref)
