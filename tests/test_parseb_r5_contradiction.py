"""PARSEB R5 (16/11): nhãn AI nói nhiều hơn câu trích của chính nó thì bị bỏ.

Ca thật trên bộ giữ riêng 6: "sắp trống" -> "Vào ở ngay"; "nhà trống ko nội thất" -> "Vào ở ngay";
"Available from late October" -> "Vào ở ngay"; "đường 5m5" -> "Hẻm rộng 5m5".
Mỗi luật có test ngược: gỡ luật (monkeypatch hàm về False) thì nhãn sai lọt lại.
"""
import pytest

from db import listing_rules as lr


def _merge(text, vi, quote):
    return lr.merge_ai_highlights([], [{"vi": vi, "quote": quote}], text)


WRONG = [
    ("CĂN HỘ 1PN ĐẸP KENG SẮP TRỐNG NGAY KHU AN THƯỢNG", "Vào ở ngay", "SẮP TRỐNG NGAY"),
    ("mặt tiền đường 5,5 nhà 3 phòng ngủ nhà trống ko nội thất giá 7tr", "Vào ở ngay", "nhà trống ko nội thất"),
    ("Fully furnished. Available from late October 2026. 1-year lease", "Vào ở ngay", "Available from late October 2026"),
    ("Nhà diện tích 120m2, đường 5m5 đậu đỗ ô tô 24/7", "Hẻm rộng 5m5, đậu ô tô 24/7", "đường 5m5 đậu đỗ ô tô 24/7"),
]
WRONG.append(("Căn hộ full nội thất. Chỉ cần xách vali vào ở! Available from late October 2026",
              "Vào ở ngay", "Chỉ cần xách vali vào ở"))
WRONG.append(("Studio đầy đủ nội thất, chỉ cần xách vali vào ở! Ngay chợ", "Vào ở ngay", "chỉ cần xách vali vào ở"))
RIGHT = [
    ("Available from today. 1BR 10M", "Vào ở ngay", "Available from today."),
    ("Available from: NOW", "Vào ở ngay", "Available from: NOW"),
    ("Studio 8M available from 1 Dec. 1BR: move-in ready", "Vào ở ngay", "move-in ready"),
    ("Căn đầy đủ nội thất, trống sẵn, xách vali vào ở ngay", "Vào ở ngay", "trống sẵn, xách vali vào ở ngay"),
    ("Kiệt ô tô – cách đường Lê Độ chỉ 20m, nhà 3 tầng", "Kiệt ô tô, cách đường chính 20m", "cách đường Lê Độ chỉ 20m"),
    ("Trống sẵn, không nội thất, vào ở ngay được", "Vào ở ngay", "vào ở ngay được"),
    ("Trống sẵn – nhận phòng ngay, nội thất đầy đủ", "Vào ở ngay", "Trống sẵn – nhận phòng ngay"),
    ("Available now, fully furnished", "Vào ở ngay", "Available now"),
    ("Nhà trống sẵn, dọn vào ở ngay được", "Vào ở ngay", "dọn vào ở ngay được"),
    ("Nhà trong hẻm rộng 5m5, ô tô vào tận nơi", "Hẻm rộng 5m5", "hẻm rộng 5m5, ô tô vào tận nơi"),
    ("Nhà ngõ rộng 4m, gần biển", "Ngõ rộng 4m", "ngõ rộng 4m"),
]


@pytest.mark.parametrize("text,vi,quote", WRONG)
def test_contradicting_label_is_dropped(text, vi, quote):
    assert _merge(text, vi, quote) == []


@pytest.mark.parametrize("text,vi,quote", RIGHT)
def test_supported_label_is_kept(text, vi, quote):
    assert _merge(text, vi, quote) == [vi]


@pytest.mark.parametrize("text,vi,quote", WRONG)
def test_mutation_without_the_rule_the_wrong_label_comes_back(monkeypatch, text, vi, quote):
    monkeypatch.setattr(lr, "_hl_label_contradicts_quote", lambda *a: False)
    assert _merge(text, vi, quote) == [vi]
