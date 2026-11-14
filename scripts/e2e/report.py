import json
from pathlib import Path

def write_report(path, results, metadata=None):
    Path(path).write_text(json.dumps({"synthetic": True, "results": results,
                                      "metadata": metadata or {}}, ensure_ascii=False, indent=2),
                          encoding="utf-8")

def line(result):
    return (f"{result['code']}  {result['status']}    chạm {result.get('taps', 0)} · "
            f"tin {result.get('messages', 0)} · nút_max {result.get('max_buttons', 0)} · "
            f"lỗi {result.get('errors', 0)} · dữ_liệu {result.get('data', 'không đổi')} · {result.get('seconds', 0)} s")
