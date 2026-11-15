"""SECFIX15 AI3 (REPORT.md 7.3/7.4 muc 4): tran tong 5 USD/ngay tinh ca loi goi AI dang chay.

Truoc ban sua: reserve ghi dong gia 0, chi settle moi cong tien -> N loi goi song song deu thay tong cu
va deu duoc qua. Sau ban sua: reserve dat truoc gia xau nhat, settle chot gia that (tra lai phan thua).
"""
import pathlib
import sys
import threading

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "sec3"))

import pytest  # noqa: E402

from sec3_harness import BROKER, HAIKU, KEVIN, OTHER, bud, sbud, sec, world  # noqa: E402,F401

# Lan goi xau nhat theo bao cao 7.1/7.2: dau vao cat 8000 ky tu, dau ra max_tokens 2048.
WORST_IN, WORST_OUT = 8000, 2048


def _parallel_reserve(bud, n, uid_base=900000):
    gate = threading.Barrier(n)
    got, errors = [], []

    def one(i):
        try:
            gate.wait()
            got.append(bud.mod.reserve("listing_ai", actor=(uid_base + i, "broker")))
        except Exception as exc:
            errors.append(exc)
    threads = [threading.Thread(target=one, args=(i,)) for i in range(n)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(60)
    assert errors == []
    assert len(got) == n
    return [g for g in got if g is not None]


def test_parallel_calls_cannot_push_the_total_past_the_budget(bud):
    bud.spend(4.95)
    granted = _parallel_reserve(bud, 100)
    assert granted, "khong loi goi nao duoc qua: phep thu khong do duoc gi"
    worst = bud.mod.cost_usd(HAIKU, WORST_IN, WORST_OUT)
    for ticket in granted:                      # moi loi goi duoc qua hoa ra deu la ca xau nhat
        bud.mod.settle(ticket, HAIKU, WORST_IN, WORST_OUT)
    assert bud.mod.spent_today_usd() <= 5.0 + worst + 1e-9


def test_a_call_in_flight_counts_toward_the_total(bud):
    assert bud.mod.spent_today_usd() == 0
    ticket = bud.mod.reserve("listing_ai", actor=(BROKER, "broker"))
    assert ticket is not None
    assert bud.mod.spent_today_usd() >= bud.mod.cost_usd(HAIKU, WORST_IN, WORST_OUT)
    bud.mod.settle(ticket, HAIKU, 1500, 90)
    assert bud.mod.spent_today_usd() == pytest.approx(bud.mod.cost_usd(HAIKU, 1500, 90))


def test_a_failed_call_gives_the_hold_back(bud):
    ticket = bud.mod.reserve("reply_ai", actor=(OTHER, "broker"))
    assert ticket is not None
    assert bud.mod.spent_today_usd() > 0
    bud.mod.settle(ticket, HAIKU, 0, 0, ok=False)
    assert bud.mod.spent_today_usd() == 0


def test_exempt_accounts_still_pass_when_holds_fill_the_budget(sbud):
    sbud.spend(4.99)
    _parallel_reserve(sbud, 20)                 # cho giu cua moi gioi thuong lap day tran
    assert sbud.mod.reserve("listing_ai", actor=(BROKER, "broker")) is None
    assert sbud.mod.reserve("listing_ai", actor=(KEVIN, "broker")) is not None
