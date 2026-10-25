"""Gate round 2 helper (not collected): render the main bot screens for the
three brokers and dump every message, with wrong-word and mid-sentence capital
counts, to C:\\tmp\\pron_sweep_r2.json."""
import json

import test_pron_bot_sweep as sw
from pron_harness import Harness, assert_no_wrong_address, run
from test_pron_gate_r2 import _MID_CAP


def test_dump(monkeypatch, tmp_path):
    out = {}
    for name in sorted(sw.CASES):
        h = Harness(monkeypatch, tmp_path, name=f"sw_{name}.db")
        ids = h.three(8700)
        for uid in ids.values():
            sw._seed(uid)

        async def go():
            for p, uid in ids.items():
                since = len(h.outbox)
                try:
                    await sw.CASES[name](h, uid)
                except Exception as exc:
                    out.setdefault(name, {})[p or "none"] = {"error": repr(exc)}
                    continue
                seen = h.texts_to(uid, since)
                wrong, caps = [], []
                for t in seen:
                    try:
                        assert_no_wrong_address(t, p, name)
                    except AssertionError as e:
                        wrong.append(str(e.args[0])[:200])
                    caps += [m.group(0) for m in _MID_CAP.finditer(t)]
                out.setdefault(name, {})[p or "none"] = {
                    "messages": len(seen), "wrong": wrong, "mid_caps": caps,
                    "texts": seen}
        run(go())
        h.close()
    with open(r"C:\tmp\pron_sweep_r2.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
