"""Streamlit dashboard cho Day 13 Observability Lab.

Đọc trực tiếp `data/logs.jsonl` và dựng 6 panel theo contract trong
`config/dashboard.yaml`: latency, traffic, errors, cost, tokens, quality.
Chạy: streamlit run scripts/dashboard_app.py
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import streamlit as st
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
LOG_PATH = REPO_ROOT / "data" / "logs.jsonl"
CONTRACT_PATH = REPO_ROOT / "config" / "dashboard.yaml"


@st.cache_data(ttl=5)
def load_contract() -> dict:
    return yaml.safe_load(CONTRACT_PATH.read_text(encoding="utf-8"))["dashboard"]


def load_logs() -> pd.DataFrame:
    if not LOG_PATH.exists():
        return pd.DataFrame()
    rows = []
    for line in LOG_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows)
    df["ts"] = pd.to_datetime(df["ts"], utc=True, errors="coerce")
    return df


def threshold_badge(value: float | None, threshold: dict, higher_is_bad: bool) -> str:
    if value is None or pd.isna(value):
        return "—"
    op = threshold["operator"]
    limit = threshold["value"]
    ok = value <= limit if op == "lte" else value >= limit
    return "🟢 đạt SLO" if ok else "🔴 vi phạm SLO"


def main() -> None:
    st.set_page_config(page_title="Day 13 AI Observability", layout="wide")
    contract = load_contract()
    panels = {p["id"]: p for p in contract["panels"]}

    st.title(contract["title"])
    window_minutes = st.sidebar.slider(
        "Time range (phút)", 5, 180, contract["time_range_minutes"], step=5
    )
    st.sidebar.caption(f"Refresh contract: {contract['refresh_seconds']}s (bấm nút để refresh)")
    if st.sidebar.button("🔄 Refresh ngay"):
        st.cache_data.clear()

    df = load_logs()
    if df.empty:
        st.warning("Chưa có data/logs.jsonl. Hãy chạy API và scripts/load_test.py trước.")
        return

    now = datetime.now(timezone.utc)
    window_start = now - timedelta(minutes=window_minutes)
    df = df[df["ts"] >= window_start]

    requests = df[df["event"] == "request_received"]
    responses = df[df["event"] == "response_sent"]
    failures = df[df["event"] == "request_failed"]

    st.caption(
        f"Time range: last {window_minutes} min "
        f"({window_start.strftime('%H:%M:%S')} → {now.strftime('%H:%M:%S')} UTC) · "
        f"{len(requests)} requests · {len(failures)} failures"
    )

    col1, col2, col3 = st.columns(3)
    col4, col5, col6 = st.columns(3)

    # 1. Latency (ms) — p50/p95/p99
    with col1:
        p = panels["latency"]
        st.subheader(f"⏱️ {p['title']}")
        if not responses.empty:
            lat = responses["latency_ms"].dropna()
            p50, p95, p99 = lat.quantile([0.5, 0.95, 0.99])
            st.metric("p95 (ms)", f"{p95:.0f}", help=f"threshold p95 {p['threshold']['operator']} {p['threshold']['value']} {p['unit']}")
            st.write(f"p50={p50:.0f} ms · p95={p95:.0f} ms · p99={p99:.0f} ms")
            st.write(threshold_badge(p95, p["threshold"], higher_is_bad=True))
            st.line_chart(responses.set_index("ts")["latency_ms"])
        else:
            st.info("Chưa có response_sent trong cửa sổ này.")

    # 2. Traffic — request/phút
    with col2:
        p = panels["traffic"]
        st.subheader(f"📈 {p['title']}")
        if not requests.empty:
            per_min = requests.set_index("ts").resample("1min").size()
            rate = per_min.mean() if len(per_min) else 0
            st.metric("requests/phút (avg)", f"{rate:.1f}", help=f"threshold {p['threshold']['operator']} {p['threshold']['value']} {p['unit']}")
            st.write(threshold_badge(rate, p["threshold"], higher_is_bad=False))
            st.bar_chart(per_min)
        else:
            st.info("Chưa có request_received trong cửa sổ này.")

    # 3. Errors — rate % + breakdown theo error_type
    with col3:
        p = panels["errors"]
        st.subheader(f"🚨 {p['title']}")
        total_req = len(requests)
        total_fail = len(failures)
        error_rate = (total_fail / total_req * 100) if total_req else 0.0
        st.metric("Error rate (%)", f"{error_rate:.2f}", help=f"threshold {p['threshold']['operator']} {p['threshold']['value']}{p['unit']}")
        st.write(threshold_badge(error_rate, p["threshold"], higher_is_bad=True))
        if not failures.empty and "error_type" in failures:
            st.bar_chart(failures["error_type"].value_counts())
        else:
            st.caption("Không có lỗi trong cửa sổ này.")

    # 4. Cost — tổng theo phút + toàn cửa sổ
    with col4:
        p = panels["cost"]
        st.subheader(f"💵 {p['title']}")
        if not responses.empty:
            total_cost = responses["cost_usd"].sum()
            st.metric("Tổng cost (USD)", f"{total_cost:.4f}", help=f"threshold total {p['threshold']['operator']} {p['threshold']['value']} {p['unit']}")
            st.write(threshold_badge(total_cost, p["threshold"], higher_is_bad=True))
            cost_per_min = responses.set_index("ts").resample("1min")["cost_usd"].sum()
            st.bar_chart(cost_per_min)
        else:
            st.info("Chưa có dữ liệu cost.")

    # 5. Tokens — tổng in/out
    with col5:
        p = panels["tokens"]
        st.subheader(f"🔤 {p['title']}")
        if not responses.empty:
            tin = responses["tokens_in"].sum()
            tout = responses["tokens_out"].sum()
            st.metric("Tokens in / out", f"{tin:.0f} / {tout:.0f}")
            worst = max(tin, tout)
            st.write(threshold_badge(worst, p["threshold"], higher_is_bad=True))
            st.bar_chart(pd.DataFrame({"tokens_in": [tin], "tokens_out": [tout]}).T)
        else:
            st.info("Chưa có dữ liệu token.")

    # 6. Quality proxy — mean
    with col6:
        p = panels["quality"]
        st.subheader(f"✅ {p['title']}")
        if not responses.empty and "quality_score" in responses:
            mean_q = responses["quality_score"].dropna().mean()
            st.metric("Quality score (mean)", f"{mean_q:.2f}", help=f"threshold {p['threshold']['operator']} {p['threshold']['value']} ({p['unit']})")
            st.write(threshold_badge(mean_q, p["threshold"], higher_is_bad=False))
            st.line_chart(responses.set_index("ts")["quality_score"])
        else:
            st.info("Chưa có dữ liệu quality.")


if __name__ == "__main__":
    main()
