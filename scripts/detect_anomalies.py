from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app.pii import scrub_text


def percentile(values: list[float], p: int) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, round((p / 100) * len(ordered) + 0.5) - 1))
    return float(ordered[index])


def load_jsonl(path: Path) -> list[dict]:
    records = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            records.append(json.loads(line))
    return records


def dashboard_thresholds(path: Path) -> tuple[float, float]:
    panels = yaml.safe_load(path.read_text(encoding="utf-8"))["dashboard"]["panels"]
    by_id = {panel["id"]: panel for panel in panels}
    return float(by_id["latency"]["threshold"]["value"]), float(
        by_id["errors"]["threshold"]["value"]
    )


def analyze(records: list[dict], latency_slo_ms: float, error_slo_pct: float) -> dict:
    latency_values = [float(record["latency_ms"]) for record in records if record.get("event") == "response_sent"]
    request_count = sum(record.get("event") == "request_received" for record in records)
    error_count = sum(record.get("event") == "request_failed" for record in records)
    pii_leak_lines = sum(scrub_text(json.dumps(record, ensure_ascii=False)) != json.dumps(record, ensure_ascii=False) for record in records)
    p95 = percentile(latency_values, 95)
    error_rate = (error_count / request_count * 100) if request_count else 0.0
    alerts = []
    if pii_leak_lines:
        alerts.append("pii_leak_detected")
    if p95 > latency_slo_ms:
        alerts.append("latency_p95_exceeds_slo")
    if error_rate > error_slo_pct:
        alerts.append("error_rate_exceeds_slo")
    return {
        "records_analyzed": len(records),
        "pii_leak_lines": pii_leak_lines,
        "latency_p95_ms": round(p95, 2),
        "latency_slo_ms": latency_slo_ms,
        "error_rate_pct": round(error_rate, 2),
        "error_rate_slo_pct": error_slo_pct,
        "alerts": alerts,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Detect PII, latency, and error-rate anomalies in JSONL logs.")
    parser.add_argument("--logs", type=Path, default=Path("data/logs.jsonl"))
    parser.add_argument("--dashboard-config", type=Path, default=Path("config/dashboard.yaml"))
    parser.add_argument("--fail-on-anomaly", action="store_true")
    args = parser.parse_args()
    latency_slo, error_slo = dashboard_thresholds(args.dashboard_config)
    result = analyze(load_jsonl(args.logs), latency_slo, error_slo)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if args.fail_on_anomaly and result["alerts"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
