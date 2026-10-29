"""Round-12 mutation proof: break a domain function, never the transport entrypoint."""
import importlib
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.e2e import runner

MUTATIONS = {
    **{f"E{i}": ("db", "get_listing") for i in range(1, 11)},
    **{f"S{i}": ("db", "get_client") for i in range(1, 13)},
    "S6": ("db", "get_listing"),
    "S11": ("db", "get_listing"),
    **{f"R{i}": ("db.share", "get_share_page") for i in range(1, 11)},
    **{f"V{i}": ("db", "get_viewing") for i in range(1, 12)},
}

def _bad(original):
    name = getattr(original, "__name__", "")
    def replacement(*args, **kwargs):
        if name == "get_listing": return {"id": "mutated", "status": "submitted", "parsed": {"price_vnd": 1}}
        if name == "get_client": return {"id": "mutated", "sent_listings": []}
        if name == "get_share_page": return None
        if name == "get_viewing": return {"id": "mutated", "client_id": "mutated", "status": "cancelled"}
        return original(*args, **kwargs)
    return replacement

def main():
    rows=[]
    for code,(module_name,function_name) in MUTATIONS.items():
        runner.safety_check(); sim=runner.Simulation(); module=importlib.import_module(module_name); original=getattr(module,function_name); setattr(module,function_name,_bad(original))
        try:
            scenario=importlib.import_module(f"scripts.e2e.scenarios.{code[0].lower()}")
            scenario.run_one(sim,code)
            rows.append((code,f"{module_name}.{function_name}","ĐẠT (mutation không làm đỏ)"))
        except AssertionError:
            rows.append((code,f"{module_name}.{function_name}","CHƯA ĐẠT (đúng: kiểm chính đỏ)"))
        except Exception as exc:
            rows.append((code,f"{module_name}.{function_name}",f"CHƯA ĐẠT (đỏ do lỗi vận chuyển: {type(exc).__name__})"))
        finally: setattr(module,function_name,original)
    print("selfcheck scenario | break | result")
    for row in rows: print(" | ".join(row))
    if any("ĐẠT (mutation" in row[2] for row in rows): raise SystemExit(1)

if __name__ == "__main__": main()
