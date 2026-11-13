"""Offline E2E runner."""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..")))
import _layout  # noqa: E402,F401
import argparse, importlib, json, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
CORPUS_PATH = ROOT / ".coord" / "fwdfix" / "sim" / "corpus.json"
DEFAULT_RUN_ROOT = Path(r"C:\tmp\e2e_run")
WORKTREE_RUN_ROOT = ROOT / "_e2e_run"
RUN_ROOT = Path(os.environ.get("E2E_RUN_DIR", str(DEFAULT_RUN_ROOT))).expanduser()
DB_PATH = RUN_ROOT / f"run_{os.getpid()}.sqlite"
_SCENARIO_NO = 0
LEGACY_FAMILIES = "OLCSERVXZTP"
CODE_FAMILIES = LEGACY_FAMILIES + "QFK"   # Q = broker-style intake family; K = bot khách thuê; handler takes (sim, code)
SCENARIO_COUNTS = {"O":9,"L":15,"E":10,"C":10,"S":12,"R":11,
                   "V":11,"T":9,"P":7,"X":8,"Z":13,"Q":41,"F":9,"K":39}


def load_corpus(path=CORPUS_PATH):
    """Read the anonymised real-post corpus used by forward simulations."""
    with Path(path).open(encoding="utf-8") as source:
        return {item["n"]: item["text"] for item in json.load(source)}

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
    os.environ.update({"TRANSLATION_ENABLED":"0", "TELEGRAM_BOT_TOKEN":"123456:SIMULATION-ONLY", "WEBAPP_DEV":"0", "NO_PROXY":"127.0.0.1,localhost",
                       "RENTER_BOT_TOKEN":"222222:RENTER-SIMULATION"})
def build_catalogue():
    return [f"{family}{number}"
            for family, count in SCENARIO_COUNTS.items()
            for number in range(1, count + 1)]


def lanes():
    """Return the registered scenario handlers in catalogue order."""
    handlers = {}
    for family in CODE_FAMILIES:
        module_name = family.lower()
        if family == "P":
            module_name = "p"
        module = importlib.import_module(f"scripts.e2e.scenarios.{module_name}")
        handlers[family] = module.run_one
    modules = {family: importlib.import_module(f"scripts.e2e.scenarios.{family.lower()}") for family in "FK"}
    return [(code, handlers[code[0]]) for code in build_catalogue()
            if code[0] not in modules or code in modules[code[0]].RUNNERS]
class Simulation:
    def __init__(self):
        from scripts.e2e.fake_clock import FakeClock
        from scripts.e2e.fake_telegram import BotLayer, RenterBotLayer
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
        from scripts.e2e.fake_telegram import install_photo_boundary
        install_photo_boundary()   # không để bot gọi getFile/tải ảnh qua mạng thật
        self.clock = FakeClock()
        self.bot = BotLayer(self.clock)
        self.renter_bot = RenterBotLayer(self.clock)   # bot khách thuê: hàng gửi riêng, đồng hồ chung
        self.seed = load_seed(db); self.corpus = load_corpus(); self.db_path = os.environ["BOT_DB_PATH"]
def main(argv=None):
    safety_check(); sys.path.insert(0, str(ROOT))
    from scripts.e2e.report import line, write_report
    p=argparse.ArgumentParser(); p.add_argument("--all",action="store_true"); p.add_argument("--smoke",action="store_true"); p.add_argument("--scenario"); p.add_argument("--family", help="chạy cả một họ, ví dụ K"); args=p.parse_args(argv)
    results=[]
    selected_lanes = lanes()
    if args.scenario:
        selected_lanes = [(code, fn) for code, fn in selected_lanes if code in args.scenario.split(",")]
    if args.family:
        selected_lanes = [(code, fn) for code, fn in selected_lanes if code[0] == args.family]
    for code, fn in selected_lanes:
        os.environ["E2E_FAMILY"] = code[0]
        import time as _time
        sim=Simulation(); began=_time.perf_counter()
        try:
            raw = fn(sim, code) if code[0] in CODE_FAMILIES else fn(sim)
            value=dict(raw, status=raw.get("status", "ĐẠT"), family=code[0])
        except Exception as exc: value={"code":code,"status":"CHƯA ĐẠT","error":repr(exc),"actual":sim.bot.texts()[-2:],"messages":len(sim.bot.outbox),"taps":len(sim.bot.taps),"errors":1,"family":code[0]}
        finally:
            if code[0] == "K":
                from scripts.e2e import renter_support
                renter_support.restore_env()   # trả lại LISTING_AI / ANTHROPIC_API_KEY sau kịch bản K
        value["seconds"] = round(_time.perf_counter() - began, 1)
        results.append(value); print(line(value))
    if args.all: print(f"catalogue={len(build_catalogue())} (các họ khác CHƯA DỰNG)")
    report_name = "latest-report.json" if args.all else "single-report.json"
    write_report(RUN_ROOT/report_name, results, {"catalogue":build_catalogue(),
                                                 "run_scope": "all" if args.all else "single"})
if __name__ == "__main__": main()
