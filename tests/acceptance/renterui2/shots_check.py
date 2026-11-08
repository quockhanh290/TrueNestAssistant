"""RENTERUI2 picture gate (closing round only; NOT a pytest file). Opus round 0, 08/11/2026. R21: do not edit.

Run (from the worktree root):  python tests/acceptance/renterui2/shots_check.py [--out DIR]
It runs shots_rui2.py through pytest (the worlds need pytest fixtures) with a fresh BOT_DB_PATH, then prints every
failed check and exits 1 if there is any. Never imports the app itself (the real broker_bot.db stays untouched).

Checks (ideas from UI/mock-renter-2026-11-08/tools/check.py), hub s6, offers s7, detail s7b, light + dark:
  C1 the one [data-q=main] ends above the bottom bar (or 844) - no scroll needed for the main answer.
  C2 at most one bar, at most 2 buttons; none on the hub.
  C3 the page colour behind the cards differs between light and dark (palette follows colorScheme).
  C4 no request leaves 127.0.0.1 (except telegram-web-app.js and maps.googleapis.com).
  C5 price in Space Grotesk, body in Be Vietnam Pro.  C6 no sideways scroll.
Then LOOK at <out>/*.png next to UI/mock-renter-2026-11-08/shots (direction B) - a human/Sonnet step.
"""
import argparse
import json
import os
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(pathlib.Path(tempfile.gettempdir()) / "rui2_shots"))
    out = pathlib.Path(ap.parse_args().out)
    out.mkdir(parents=True, exist_ok=True)
    fails_file = out / "fails.json"
    if fails_file.exists():
        fails_file.unlink()
    env = dict(os.environ, BOT_DB_PATH=str(pathlib.Path(tempfile.mkdtemp(prefix="rui2_shots_")) / "shots.db"),
               RUI2_SHOTS_OUT=str(out))
    run = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(HERE / "shots_rui2.py")],
                         env=env, cwd=str(HERE.parents[2]))
    fails = json.loads(fails_file.read_text(encoding="utf-8")) if fails_file.exists() else []
    light, dark = (out / "bg-hub-light.txt"), (out / "bg-hub-dark.txt")
    if light.exists() and dark.exists() and light.read_text() == dark.read_text():
        fails.append({"screen": "s6-hub", "fail": "C3 light and dark page colours are the same"})
    if run.returncode != 0:
        fails.append({"screen": "runner", "fail": f"pytest exit {run.returncode}"})
    for item in fails:
        print("FAIL", item["screen"], item["fail"])
    print(f"pictures: {out}  fails: {len(fails)}")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
