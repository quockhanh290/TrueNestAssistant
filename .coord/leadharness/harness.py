#!/usr/bin/env python3
"""Read-only comparison harness for four RID rules and the local Radar rules."""

from __future__ import annotations

import ast
import hashlib
import importlib.util
import inspect
import json
import math
from pathlib import Path
import sys
from typing import Any, Callable


HERE = Path(__file__).resolve().parent
LABELS = Path(r"D:\RentInDanang\_scratch\pulse_eval\labeled_r1r2.json")
RID_VARIANTS = (
    ("f0593780", Path(r"D:\RentInDanang\rental-leads\demand_pulse_intent.py")),
    ("8d59f743", Path(r"D:\RentInDanang\DanangRental\rental-leads\demand_pulse_intent.py")),
    ("8b68b63a", Path(r"D:\RentInDanang\DanangRental-v2\rental-leads\demand_pulse_intent.py")),
    ("85e6ddb7", Path(r"D:\RentInDanang\DanangRental-v2-pullops\rental-leads\demand_pulse_intent.py")),
)
RID_AI = Path(r"D:\RentInDanang\DanangRental-v2-pullops\rental-leads\pulse_ai.py")
RADAR_DIR = HERE / "radar_src"
RADAR_CLASSIFIER = RADAR_DIR / "classifier_ml.py"
RADAR_LEGACY = RADAR_DIR / "legacy" / "demand_pulse_intent.py"
RADAR_AI = RADAR_DIR / "llm_analyzer.py"


def digest(path: Path, algorithm: str = "sha256") -> str:
    h = hashlib.new(algorithm)
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def load_module(name: str, path: Path, search_paths: list[Path]):
    for item in reversed(search_paths):
        sys.path.insert(0, str(item))
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        if not spec or not spec.loader:
            raise ImportError(f"không tạo được spec cho {path}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        for _ in search_paths:
            sys.path.pop(0)


def call_with_known_inputs(function: Callable[..., Any], row: dict[str, Any]) -> Any:
    values = {
        "text": row.get("text", ""), "post_text": row.get("text", ""),
        "content": row.get("text", ""), "post_id": row.get("id"), "id": row.get("id"),
        "post_url": row.get("url"), "url": row.get("url"), "group": row.get("group"),
        "group_id": row.get("group"), "group_name": row.get("group"), "author": "",
        "author_name": "", "author_display_name": "", "poster_name": "",
    }
    signature = inspect.signature(function)
    args: list[Any] = []
    kwargs: dict[str, Any] = {}
    for parameter in signature.parameters.values():
        if parameter.kind in (parameter.VAR_POSITIONAL, parameter.VAR_KEYWORD):
            continue
        if parameter.name in values:
            value = values[parameter.name]
        elif parameter.default is not parameter.empty:
            continue
        else:
            raise TypeError(f"tham số bắt buộc không biết: {parameter.name}{signature}")
        if parameter.kind == parameter.POSITIONAL_ONLY:
            args.append(value)
        else:
            kwargs[parameter.name] = value
    return function(*args, **kwargs)


def truthy_prediction(value: Any) -> bool | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"1", "true", "yes", "lead", "seeker", "housing", "question"}:
            return True
        if normalized in {"0", "false", "no", "not", "non_lead", "not_seeker", "listing", "unknown"}:
            return False
    if isinstance(value, dict):
        for key in ("is_lead", "lead", "seeker", "prediction", "positive", "matched", "result"):
            if key in value:
                parsed = truthy_prediction(value[key])
                if parsed is not None:
                    return parsed
        if "intent" in value and "topics" in value:
            return value["intent"] == "QUESTION" and "HOUSING" in (value["topics"] or [])
    return None


def dict_pick(result: Any, names: tuple[str, ...]) -> bool | None:
    if not isinstance(result, dict):
        return None
    lowered = {str(key).lower(): value for key, value in result.items()}
    for name in names:
        if name in lowered:
            parsed = truthy_prediction(lowered[name])
            if parsed is not None:
                return parsed
    return None


def radar_parts(result: Any) -> tuple[bool | None, bool | None, bool | None]:
    """Extract layer B, service-ad veto, and final from classify_ml's returned value."""
    if isinstance(result, (tuple, list)) and len(result) >= 3:
        return truthy_prediction(result[-3]), truthy_prediction(result[-2]), truthy_prediction(result[-1])
    # classifier_ml.py:535-558 records layer B in its ``ml:*`` reasons;
    # :592-598 applies the service veto and returns final ``is_demand``.
    reasons = result.get("reasons", []) if isinstance(result, dict) else []
    layer_b = dict_pick(result, ("layer_b", "class_b", "stage_b", "ml", "ml_result", "b"))
    if layer_b is None and isinstance(reasons, list):
        layer_b = any(str(reason).startswith(("ml:seeking:", "ml:structural:")) for reason in reasons)
    veto = dict_pick(result, ("service_veto", "veto_service", "service_ad", "is_service_ad", "veto"))
    if veto is None and isinstance(reasons, list):
        veto = "ml:veto_service_ad" in reasons
    final = dict_pick(result, ("final", "final_result", "is_demand", "is_lead", "lead", "seeker", "prediction", "result"))
    if final is None:
        final = truthy_prediction(result)
    return layer_b, veto, final


def lead_from_intent(result: dict[str, Any]) -> bool:
    return result.get("intent") == "QUESTION" and "HOUSING" in (result.get("topics") or [])


def confusion(rows: list[dict[str, Any]], field: str) -> dict[str, Any]:
    usable = [row for row in rows if row.get(field) is not None]
    tp = sum(row["label"] == "seeker" and row[field] for row in usable)
    fp = sum(row["label"] != "seeker" and row[field] for row in usable)
    fn = sum(row["label"] == "seeker" and not row[field] for row in usable)
    tn = sum(row["label"] != "seeker" and not row[field] for row in usable)
    return {
        "TP": tp, "FP": fp, "FN": fn, "TN": tn,
        "precision": tp / (tp + fp) if tp + fp else None,
        "recall": tp / (tp + fn) if tp + fn else None, "n": len(usable),
    }


def grouped(rows: list[dict[str, Any]], field: str, key: str) -> dict[str, dict[str, Any]]:
    return {value: confusion([r for r in rows if str(r[key]) == value], field)
            for value in sorted({str(row[key]) for row in rows})}


def metric_text(metric: dict[str, Any]) -> str:
    pct = lambda value: "N/A" if value is None else f"{100 * value:.1f}%"
    return (f"TP={metric['TP']} FP={metric['FP']} FN={metric['FN']} TN={metric['TN']} "
            f"độ đúng={pct(metric['precision'])} bắt được={pct(metric['recall'])} n={metric['n']}")


def compact_group(metrics: dict[str, dict[str, Any]]) -> str:
    return "; ".join(f"{name}: {metric_text(value)}" for name, value in metrics.items())


def literal_constants(path: Path) -> dict[str, Any]:
    constants: dict[str, Any] = {}
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if isinstance(target, ast.Name):
                    try:
                        constants[target.id] = ast.literal_eval(node.value)
                    except (ValueError, TypeError):
                        pass
    return constants


def estimate_ai(path: Path, rows: list[dict[str, Any]], kind: str) -> dict[str, Any]:
    constants = literal_constants(path) if path.exists() else {}
    prompt = "\n".join(value for key, value in constants.items()
                       if isinstance(value, str) and ("PROMPT" in key.upper() or "SYSTEM" in key.upper()))
    model = next((value for key, value in constants.items()
                  if isinstance(value, str) and (key == "DEFAULT_MODEL" or "MODEL" in key.upper())), "không rõ")
    input_tokens = sum(math.ceil((len(prompt) + len(row.get("text", ""))) / 4) for row in rows)
    output_tokens = 40 * len(rows)
    prices = constants.get("PRICES", {})
    price = prices.get(model) if isinstance(prices, dict) else None
    cost = None
    if isinstance(price, (tuple, list)) and len(price) >= 2:
        cost = (input_tokens * float(price[0]) + output_tokens * float(price[1])) / 1_000_000
    return {"kind": kind, "source_present": path.exists(), "model": model, "input_tokens_est": input_tokens,
            "output_tokens_est": output_tokens, "cost_usd_est": cost,
            "method": "ceil((ký tự prompt+bài)/4), giả định 40 token đầu ra/bài; không gọi AI"}


def mismatch_ids(rows: list[dict[str, Any]], field: str) -> str:
    wrong = [str(row["id"]) for row in rows if row.get(field) is not None
             and row[field] != (row["label"] == "seeker")]
    return ",".join(wrong) if wrong else "không có/N/A"


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.dont_write_bytecode = True
    rows: list[dict[str, Any]] = [dict(row) for row in json.loads(LABELS.read_text(encoding="utf-8"))]
    checks: dict[str, tuple[bool, str]] = {}
    seeker_count = sum(row.get("label") == "seeker" for row in rows)
    not_count = sum(row.get("label") == "not" for row in rows)
    checks["SC1"] = (len(rows) == 195 and seeker_count == 94 and not_count == 101,
                     f"n={len(rows)}, seeker={seeker_count}, not={not_count}; cần 195/94/101")

    rid_fields: list[tuple[str, str, Path]] = []
    sc2_details: list[str] = []
    sc2_matches: list[str] = []
    r1 = [row for row in rows if int(row["round"]) == 1]
    for expected_prefix, path in RID_VARIANTS:
        md5 = digest(path, "md5")
        if not md5.startswith(expected_prefix):
            raise RuntimeError(f"MD5 RID đổi ngoài spec: {path} = {md5}")
        field = f"rid_{md5[:8]}"
        module = load_module(f"leadharness_{field}", path, [path.parent])
        for row in rows:
            detail = call_with_known_inputs(module.classify_post, row)
            row[field] = lead_from_intent(detail)
        a = [row for row in r1 if row["stratum"] == "A_rules_housing"]
        d = [row for row in r1 if row["stratum"] == "D_question_not_housing"]
        actual = (len(a), sum(r["label"] == "seeker" for r in a), sum(r[field] for r in a),
                  len(d), sum(r["label"] == "seeker" for r in d), sum(r[field] for r in d))
        matches = actual == (35, 34, 35, 25, 0, 0)
        if matches:
            sc2_matches.append(md5[:8])
        sc2_details.append(f"{md5[:8]} A={actual[0]}/{actual[1]}/{actual[2]} D={actual[3]}/{actual[4]}/{actual[5]}"
                           f" {'khớp' if matches else 'lệch'}")
        rid_fields.append((field, md5, path))
    checks["SC2"] = (bool(sc2_matches), "; ".join(sc2_details) + f"; tái tạo PULSE_PLAN={','.join(sc2_matches) or 'không có'}")

    radar_error: str | None = None
    radar_hashes: dict[str, str] = {}
    radar_md5: str | None = None
    radar_diff: int | None = None
    required = [RADAR_CLASSIFIER, RADAR_LEGACY]
    missing = [str(path.relative_to(HERE)) for path in required if not path.exists()]
    if missing:
        radar_error = "thiếu mã Radar cục bộ: " + ", ".join(missing)
    else:
        try:
            legacy = load_module("leadharness_radar_legacy", RADAR_LEGACY, [RADAR_DIR / "legacy", RADAR_DIR])
            classifier = load_module("leadharness_radar_classifier", RADAR_CLASSIFIER, [RADAR_DIR, RADAR_DIR / "legacy"])
            for row in rows:
                row["radar_a"] = lead_from_intent(call_with_known_inputs(legacy.classify_post, row))
                raw = call_with_known_inputs(classifier.classify_ml, row)
                row["radar_b"], row["radar_service_veto"], row["radar_final"] = radar_parts(raw)
                row["radar_raw"] = raw
            radar_md5 = digest(RADAR_LEGACY, "md5")
            match = next(((field, md5) for field, md5, _ in rid_fields if md5 == radar_md5), None)
            if match:
                radar_diff = sum(row[match[0]] != row["radar_a"] for row in rows)
                checks["SC3"] = (radar_diff == 0,
                                 f"Radar {radar_md5[:8]} so RID cùng md5 {match[1][:8]}: khác={radar_diff}")
            else:
                diffs = [f"{md5[:8]}={sum(row[field] != row['radar_a'] for row in rows)}"
                         for field, md5, _ in rid_fields]
                checks["SC3"] = (True, f"không có RID cùng md5 Radar {radar_md5[:8]}; số khác: {','.join(diffs)}")
            radar_hashes = {"classifier_ml.py": digest(RADAR_CLASSIFIER),
                            "legacy/demand_pulse_intent.py": digest(RADAR_LEGACY)}
        except Exception as exc:  # report the local source/import incompatibility as SC3, never hide it
            radar_error = f"không chạy được Radar cục bộ: {type(exc).__name__}: {exc}"
    if radar_error:
        for row in rows:
            row.update(radar_a=None, radar_b=None, radar_service_veto=None, radar_final=None, radar_raw=None)
        checks["SC3"] = (False, radar_error)

    checks["SC4"] = (True, "harness không có SSH/SCP; chỉ ghi report.md và results.jsonl trong .coord/leadharness")
    fields = rid_fields + [("radar_a", radar_md5 or "N/A", RADAR_LEGACY),
                           ("radar_b", "classify_ml:B", RADAR_CLASSIFIER),
                           ("radar_final", "classify_ml:final", RADAR_CLASSIFIER)]
    metrics = {field: {"overall": confusion(rows, field), "stratum": grouped(rows, field, "stratum"),
                       "round": grouped(rows, field, "round")} for field, _, _ in fields}

    for row in rows:
        row["preview_200"] = " ".join(row.get("text", "").split())[:200]
        row["wrong_for"] = [field for field, _, _ in fields
                            if row.get(field) is not None
                            and row[field] != (row["label"] == "seeker")]
    with (HERE / "results.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, default=str, sort_keys=True) + "\n")

    rid_ai = estimate_ai(RID_AI, rows, "RID")
    radar_ai = estimate_ai(RADAR_AI, rows, "Radar")
    exit_code = 0 if all(ok for ok, _ in checks.values()) else 1
    report = [
        "> **Cảnh báo:** Bộ nhãn lấy mẫu theo tầng (stratum), nên số tổng trên 195 bài KHÔNG đại diện tỉ lệ ngoài đời; hãy đọc theo từng tầng.",
        "# Báo cáo LEADHARNESS",
        f"- Lệnh: `python -B .coord/leadharness/harness.py`; mã thoát: **{exit_code}**.",
        f"- SHA256 nhãn: `{digest(LABELS)}`; Radar: `{json.dumps(radar_hashes, sort_keys=True)}`.",
        "- RID SHA256/MD5: " + "; ".join(f"{md5[:8]} `{digest(path)}`/`{md5}`" for _, md5, path in rid_fields) + ".",
        f"- Radar legacy MD5: `{radar_md5 or 'N/A'}`; tên tác giả không có trong nhãn nên truyền chuỗi rỗng.",
    ]
    report.extend(f"- [{'PASS' if ok else 'FAIL'}] {name}: {detail}" for name, (ok, detail) in checks.items())
    for field, identity, _ in fields:
        title = identity[:8] if field.startswith("rid_") else field.replace("radar_", "Radar ")
        report.append(f"- **{title} tổng:** {metric_text(metrics[field]['overall'])}.")
        report.append(f"- **{title} theo stratum:** {compact_group(metrics[field]['stratum'])}.")
        report.append(f"- **{title} theo round:** {compact_group(metrics[field]['round'])}.")
    vetoes = [row for row in rows if row.get("radar_service_veto")]
    veto_stratum = {s: sum(r.get("radar_service_veto") is True for r in rows if str(r["stratum"]) == s)
                    for s in sorted({str(r["stratum"]) for r in rows})}
    veto_round = {r: sum(x.get("radar_service_veto") is True for x in rows if str(x["round"]) == r)
                  for r in sorted({str(x["round"]) for x in rows})}
    report.append(f"- **Radar veto quảng cáo dịch vụ:** tổng={len(vetoes)}; stratum={veto_stratum}; round={veto_round}; id={','.join(str(r['id']) for r in vetoes) or 'không có/N/A'}.")
    report.append("- **Bài sai (id):** " + "; ".join(f"{field}={mismatch_ids(rows, field)}" for field, _, _ in fields) + ".")
    report.append(f"- **AI RID (KHÔNG gọi):** `{json.dumps(rid_ai, ensure_ascii=False, sort_keys=True)}`.")
    report.append(f"- **AI Radar (KHÔNG gọi):** `{json.dumps(radar_ai, ensure_ascii=False, sort_keys=True)}`.")
    report.append("- Chi phí/token AI chỉ là ước lượng theo độ dài chữ; chạy AI cần Khanh duyệt riêng. Chi tiết từng bài ở `results.jsonl`.")
    if len(report) > 40:
        raise RuntimeError(f"báo cáo vượt 40 dòng: {len(report)}")
    (HERE / "report.md").write_text("\n".join(report) + "\n", encoding="utf-8", newline="\n")

    for name, (ok, detail) in checks.items():
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")
    print("--- KẾT QUẢ ---")
    for field, identity, _ in fields:
        print(f"{identity[:8] if field.startswith('rid_') else field}: {metric_text(metrics[field]['overall'])}")
    print(f"AI RID: {json.dumps(rid_ai, ensure_ascii=False)}")
    print(f"AI Radar: {json.dumps(radar_ai, ensure_ascii=False)}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
