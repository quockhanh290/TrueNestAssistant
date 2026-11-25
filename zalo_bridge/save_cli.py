#!/usr/bin/env python3
"""One-shot hand-off CLI for the Zalo bridge (Node.js).

The stateful batching engine lives in JS (batch.js); handing a closed batch
to the broker bot is one stateless call into bridge_save.forward_to_bot, so
it runs as this subprocess, the same pattern as db_cli.py. The bot then
reads the post like a Telegram forward (Khanh 23/11).

Usage:
    python save_cli.py forward --tg 123 --text-file t.txt --photos dir

Photo dir: image files, sorted by filename = batch order.
Output: one JSON line on stdout.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bridge_save  # noqa: E402
from db import bridge as bridge_db  # noqa: E402


def _photo_datas(photo_dir):
    if not photo_dir or not os.path.isdir(photo_dir):
        return []
    datas = []
    for name in sorted(os.listdir(photo_dir)):
        p = os.path.join(photo_dir, name)
        if os.path.isfile(p):
            with open(p, "rb") as f:
                datas.append(f.read())
    return datas


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("forward")
    s.add_argument("--tg", type=int, required=True)
    s.add_argument("--text-file", required=True)
    s.add_argument("--photos", default="")
    s.add_argument("--src-ref", default=None)
    sub.add_parser("worker")
    args = ap.parse_args()

    if args.cmd == "worker":
        for line in sys.stdin:
            try:
                req = json.loads(line)
                cmd = req.get("cmd")
                if cmd == "answer":
                    out = bridge_save.answer_to_bot(
                        int(req["tg_id"]), req.get("text") or "", "zalo",
                        quote_ids=req.get("quote_ids") or [], src_ref=req.get("src_ref"))
                elif cmd == "relay_pending":
                    out = []
                    for row in bridge_db.pending_relays("zalo"):
                        row["options"] = json.loads(row.get("options_json") or "[]")
                        row["recipient"] = bridge_db.recipient_for("zalo", row["broker_id"])
                        out.append(row)
                elif cmd == "relay_sent":
                    bridge_db.mark_relay_sent(int(req["row_id"]),
                                              ext_msg_id=req.get("ext_id"))
                    out = {"ok": True}
                else:
                    out = {"ok": False, "error": "command"}
            except Exception as exc:  # noqa: BLE001 - JSON protocol never emits traceback
                out = {"ok": False, "error": str(exc)[:200]}
            print(json.dumps({"id": req.get("id") if 'req' in locals() else None,
                              "result": out}, ensure_ascii=False), flush=True)
        return

    try:
        with open(args.text_file, encoding="utf-8") as f:
            text = f.read()
        out = bridge_save.forward_to_bot(
            args.tg, text, _photo_datas(args.photos), channel="zalo", src_ref=args.src_ref)
        print(json.dumps(out, ensure_ascii=False))
    except Exception as e:  # noqa: BLE001 - bridge must get JSON, not a traceback
        print(json.dumps({"ok": False, "error": str(e)[:200]}))


if __name__ == "__main__":
    main()
