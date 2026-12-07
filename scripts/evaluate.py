"""Run result-based evaluation against a local demo API.

Input JSONL: question, expected_rows (list of objects), optional expected_sources
(list of source strings). Only use reviewed synthetic cases.
"""
import argparse
import json
import math
import time
from collections import Counter
from urllib.request import Request, urlopen


def canonical(rows):
    return Counter(json.dumps(row, sort_keys=True, default=str) for row in rows)


def evaluate(case, response):
    data = response.get("data") or {}
    actual = data.get("data", [])
    sources = {c["source"] for c in (response.get("transparency") or {}).get("citations", [])}
    expected = set(case.get("expected_sources", []))
    return {
        "execution_success": not response.get("error") and not data.get("error") and bool(response.get("data")),
        "result_correct": not data.get("truncated", False) and canonical(actual) == canonical(case["expected_rows"]),
        "source_recall": len(expected & sources) / len(expected) if expected else None,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("cases")
    parser.add_argument("--url", default="http://127.0.0.1:8000/api/query")
    args = parser.parse_args()
    records = []
    with open(args.cases, encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            case = json.loads(line)
            start = time.perf_counter()
            try:
                req = Request(args.url, data=json.dumps({"question": case["question"], "user_id": "offline-eval"}).encode(), headers={"Content-Type": "application/json"})
                with urlopen(req, timeout=120) as reply:
                    result = evaluate(case, json.load(reply))
            except Exception:
                result = {"execution_success": False, "result_correct": False, "source_recall": None}
            result["result_correct"] = result["execution_success"] and result["result_correct"]
            result["latency_ms"] = (time.perf_counter() - start) * 1000
            records.append(result)
            print(json.dumps({"case": len(records), **result}))
    if not records:
        raise SystemExit("No evaluation cases")
    durations = sorted(r["latency_ms"] for r in records)
    recalls = [r["source_recall"] for r in records if r["source_recall"] is not None]
    print(json.dumps({"cases": len(records), "accuracy": sum(r["result_correct"] for r in records)/len(records), "execution_success_rate": sum(r["execution_success"] for r in records)/len(records), "mean_source_recall": sum(recalls)/len(recalls) if recalls else None, **{f"p{p}_ms": durations[math.ceil(len(durations)*p/100)-1] for p in (50,95,99)}}))
    if not all(r["result_correct"] for r in records):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
