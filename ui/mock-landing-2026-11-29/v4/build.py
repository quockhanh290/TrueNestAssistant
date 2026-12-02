"""Mot lenh dung landing: python build.py [--no-export]
Thu tu BAT BUOC (gen_demos.py ghi de demos.json; gen_screens.py phai chay cuoi de doi buoc app sang man dung tay):
gen_demos -> gen_demos_two_way -> gen_demos_xbroker -> gen_demos_viewing -> gen_groups -> gen_restructure -> gen_screens -> export_static -> export_single.
gen_demos.py van in AssertionError vo hai o cuoi (da biet), nen khong coi ma thoat cua no la loi."""
import os, subprocess, sys, pathlib
V4 = pathlib.Path(__file__).resolve().parent
env = dict(os.environ, PYTHONIOENCODING="utf8")
STEPS = [("gen_demos.py", False), ("gen_demos_two_way.py", True), ("gen_demos_xbroker.py", True), ("gen_demos_viewing.py", True),
         ("gen_groups.py", True),
         ("gen_restructure.py", True), ("gen_screens.py", True)]
if "--no-export" not in sys.argv:
    STEPS += [("export_static.py", True), ("export_single.py", True)]
for name, strict in STEPS:
    r = subprocess.run([sys.executable, str(V4 / name)], cwd=V4, env=env, capture_output=True, text=True, encoding="utf8")
    print(("ok  " if r.returncode == 0 else ("warn" if not strict else "FAIL")), name, (r.stdout.strip().splitlines() or [""])[-1][:90])
    if r.returncode and strict:
        print(r.stderr[-800:]); sys.exit(1)
