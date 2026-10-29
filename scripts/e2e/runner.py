"""Offline E2E runner."""
import argparse, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RUN_ROOT = Path(r"C:\tmp\e2e_run")
WORKTREE_RUN_ROOT = ROOT / "_e2e_run"
RUN_ROOT = Path(os.environ.get("E2E_RUN_DIR", str(DEFAULT_RUN_ROOT))).expanduser()
DB_PATH = RUN_ROOT / f"run_{os.getpid()}.sqlite"
_SCENARIO_NO = 0

def reset_scenario_database():
    """Give every scenario the same clean seed, even inside --all."""
    path = Path(os.environ["BOT_DB_PATH"])
    if path.exists():
        path.unlink()
def safety_check():
    RUN_ROOT.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("BOT_DB_PATH", str(DB_PATH))
    path = Path(os.environ["BOT_DB_PATH"]).resolve()
    allowed = (DEFAULT_RUN_ROOT.resolve(), WORKTREE_RUN_ROOT.resolve())
    if RUN_ROOT.resolve() not in allowed or not any(root == path.parent or root in path.parents for root in allowed) or path.name.lower() == "broker_bot.db":
        raise SystemExit(f"E2E path unsafe: {path}")
    os.environ.update({"TRANSLATION_ENABLED":"0", "TELEGRAM_BOT_TOKEN":"123456:SIMULATION-ONLY", "WEBAPP_DEV":"0", "NO_PROXY":"127.0.0.1,localhost"})
def build_catalogue():
    return [f"{p}{n}" for p, count in {"O":9,"L":15,"E":10,"C":10,"S":12,"R":10,"V":11,"T":9,"P":7,"X":8,"Z":13}.items() for n in range(1,count+1)]
class Simulation:
    def __init__(self):
        from scripts.e2e.fake_clock import FakeClock
        from scripts.e2e.fake_telegram import BotLayer
        from scripts.e2e.seed_data import load_seed
        global _SCENARIO_NO
        _SCENARIO_NO += 1
        os.environ["BOT_DB_PATH"] = str(RUN_ROOT / f"run_{os.getpid()}_{_SCENARIO_NO}.sqlite")
        if "config" in sys.modules:
            sys.modules["config"].DB_PATH = os.environ["BOT_DB_PATH"]
        reset_scenario_database()
        import db
        from scripts.e2e.scenario_support import reset_product_state
        reset_product_state()
        self.clock, self.bot = FakeClock(), BotLayer(); self.seed = load_seed(db); self.db_path = os.environ["BOT_DB_PATH"]
def main(argv=None):
    safety_check(); sys.path.insert(0, str(ROOT))
    from scripts.e2e.report import line, write_report
    from scripts.e2e.scenarios import c,e,l,o,r,s,t,v,x,z
    from scripts.e2e.scenarios import p as pf
    p=argparse.ArgumentParser(); p.add_argument("--all",action="store_true"); p.add_argument("--smoke",action="store_true"); p.add_argument("--scenario"); args=p.parse_args(argv)
    results=[]
    lanes = [(f"O{i}", o.run_one) for i in range(1,10)] + [(f"L{i}", l.run_one) for i in range(1,16)] + [(f"C{i}", c.run_one) for i in range(1,11)]
    lanes += [(f"E{i}", e.run_one) for i in range(1,11)]
    lanes += [(f"S{i}", s.run_one) for i in range(1,13)]
    lanes += [(f"R{i}", r.run_one) for i in range(1,11)]
    lanes += [(f"V{i}", v.run_one) for i in range(1,12)]
    lanes += [(f"X{i}", x.run_one) for i in range(1,9)] + [(f"Z{i}", z.run_one) for i in range(1,14)]
    lanes += [(f"T{i}", t.run_one) for i in range(1,10)] + [(f"P{i}", pf.run_one) for i in range(1,8)]
    if args.scenario:
        lanes = [(code, fn) for code, fn in lanes if code == args.scenario]
    for code, fn in lanes:
        os.environ["E2E_FAMILY"] = code[0]
        sim=Simulation()
        try:
            raw = fn(sim, code) if code[0] in "OLCSERVXZTP".replace(" ", "") else fn(sim)
            value=dict(raw, status=raw.get("status", "ĐẠT"), family=code[0])
        except Exception as exc: value={"code":code,"status":"CHƯA ĐẠT","error":repr(exc),"actual":sim.bot.texts()[-2:],"messages":len(sim.bot.outbox),"taps":len(sim.bot.taps),"errors":1,"family":code[0]}
        results.append(value); print(line(value))
    if args.all: print(f"catalogue={len(build_catalogue())} (các họ khác CHƯA DỰNG)")
    report_name = "latest-report.json" if args.all else "single-report.json"
    write_report(RUN_ROOT/report_name, results, {"catalogue":build_catalogue(),
                                                 "run_scope": "all" if args.all else "single"})
if __name__ == "__main__": main()
