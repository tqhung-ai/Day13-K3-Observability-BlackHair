from __future__ import annotations

import json
from pathlib import Path

from app.audit import write_audit_event
from app.incidents import STATE
from app.mock_llm import FakeLLM
from scripts.detect_anomalies import analyze


def test_cost_spike_is_capped() -> None:
    previous = STATE["cost_spike"]
    STATE["cost_spike"] = True
    try:
        response = FakeLLM(max_output_tokens=120).generate("x" * 100)
    finally:
        STATE["cost_spike"] = previous
    assert response.usage.output_tokens <= 120


def test_audit_log_records_control_event(tmp_path: Path, monkeypatch) -> None:
    audit_path = tmp_path / "audit.jsonl"
    monkeypatch.setenv("AUDIT_LOG_PATH", str(audit_path))
    write_audit_event("incident_enabled", incident="cost_spike")
    record = json.loads(audit_path.read_text(encoding="utf-8"))
    assert record["event"] == "incident_enabled"
    assert record["details"] == {"incident": "cost_spike"}


def test_anomaly_detector_flags_latency_and_pii() -> None:
    records = [
        {"event": "request_received", "payload": {"message": "student@example.com"}},
        {"event": "response_sent", "latency_ms": 3500},
    ]
    result = analyze(records, latency_slo_ms=3000, error_slo_pct=2)
    assert result["pii_leak_lines"] == 1
    assert "latency_p95_exceeds_slo" in result["alerts"]
    assert "pii_leak_detected" in result["alerts"]
