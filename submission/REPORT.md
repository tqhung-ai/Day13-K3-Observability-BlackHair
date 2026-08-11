# Báo cáo Day 13 Observability

## 1. Thông tin nhóm

- Tên nhóm: BlackHair
- Repository URL: https://github.com/tqhung-ai/Day13-K3-Observability-BlackHair
- Commit nội dung đã hoàn thiện và kiểm chứng: `89cba40` (SHA HEAD cuối sau cập nhật hành chính report/evidence được nộp riêng trên Codelabs)
- Thành viên và vai trò:
  - Trần Quốc Hùng (MSSV 2A202601683) — Logging & PII (CP1)
  - Nguyễn Đức Sơn (MSSV 2A202601485) — Tracing & Prompt Version (CP2: traces, prompt v1/v2, label/rollback, dashboard, SLO & alert)
  - Nguyễn Thế Anh (MSSV 2A202601791) — Challenge investigation (CP3)

## 2. Kết quả kỹ thuật

- Điểm baseline CP0 (`validate_logs.py`): 30/100
- Điểm `validate_logs.py` cuối: 100/100 — `submission/evidence/cp1-validator-100.png`
- Tổng số traces: ≥10 (danh sách trace và metadata hiển thị trong `submission/evidence/cp2-trace-production-v1.png`; chỉ mục evidence: `submission/evidence/cp2-trace-evidence.md`)
- Số PII leak còn lại: 0
- Link/đường dẫn dashboard: `scripts/dashboard_app.py` (Streamlit, chạy `streamlit run scripts/dashboard_app.py`, mở `http://localhost:8501`)

## 3. Logging và tracing

- Evidence correlation ID: `submission/evidence/cp1-correlation-redaction.png`
- Evidence PII redaction: `submission/evidence/cp1-correlation-redaction.png`
- Evidence trace waterfall: `submission/evidence/cp2-trace-production-v1.png` — ảnh hiển thị cây trace của run `7bfb8d932ca82fd7a4e1e92719ac623a`, cùng danh sách nhiều trace ở panel bên trái; chỉ mục: `submission/evidence/cp2-trace-evidence.md`.
- Giải thích một span đáng chú ý: run/generation gốc của trace `7bfb8d932ca82fd7a4e1e92719ac623a` mất 2.65s. Metadata gắn kèm `correlation_id=req-2b8a9b55`, `doc_count=1`, `prompt_name=day13-chat`, `prompt_label=production`, `prompt_version=1`; vì vậy có thể bắt đầu từ trace khi latency tăng, rồi tra log theo correlation ID để xác định bước RAG, prompt hay LLM cần điều tra.

## 4. Prompt versioning

- Prompt name: `day13-chat`
- Version/label baseline: v1, labels `["baseline", "production"]`
- Version/label candidate: v2, labels `["candidate"]` (nội dung thêm hướng dẫn "Answer in at most 3 short sentences" để đổi format câu trả lời)
- Trace ID của mỗi version (cùng input "What is your refund policy?"):
  - Production/v1: trace `7bfb8d932ca82fd7a4e1e92719ac623a`, correlation_id `req-2b8a9b55`, `prompt_label=production`, `prompt_version=1` — ảnh `submission/evidence/cp2-trace-production-v1.png`
  - Candidate/v2: trace `84462dfc5eca3ccaa3de5838b125a222`, correlation_id `req-ecfc7f10`, `prompt_label=candidate`, `prompt_version=2` — ảnh `submission/evidence/cp2-trace-candidate-v2.png`
- Bằng chứng đổi label hoặc rollback:
  - Promote `production` → v2: trace `f4723885b4e7b53075873f6c78a50eba`, correlation_id `req-7b16519a`, `prompt_label=production`, `prompt_version=2`
  - Rollback `production` → v1: trace `e65a6db4bbe0136ddf9fd23424ecc942`, correlation_id `req-56ab31f6`, `prompt_label=production`, `prompt_version=1`
  - Xác minh thêm qua `tokens_in` trong response: v1 template → 28 input tokens, v2 template (dài hơn) → 40 input tokens, khớp đúng version đang phục vụ tại mỗi thời điểm.
  - Ảnh Langfuse Prompts UI (danh sách 2 version + label chuyển đổi qua các mốc): `submission/evidence/cp2-prompt-v1-production-initial.png` (trạng thái đầu, v1 giữ production), `cp2-prompt-v2-candidate-before-promote.png` (v2 chỉ có label candidate), `cp2-prompt-v2-production-after-promote.png` (v2 vừa được gắn production), `cp2-prompt-v1-production-after-rollback.png` (production quay lại v1 sau rollback).

## 5. Dashboard, SLO và alerts

- Kết quả `validate_dashboard.py`: `HỢP LỆ: 6/6 panel có trong dashboard contract.`
- Evidence dashboard: Streamlit app tại `scripts/dashboard_app.py`, đọc trực tiếp `data/logs.jsonl`, hiển thị đúng 6 panel (Latency p50/p95/p99, Traffic, Errors, Cost, Tokens, Quality) theo `config/dashboard.yaml`, có time range slider (mặc định 60 phút) và badge đạt/vi phạm threshold cho từng panel. Ảnh: `submission/evidence/cp2-dashboard-panels-1to3.png` (Latency/Traffic/Errors) và `submission/evidence/cp2-dashboard-panels-4to6.png` (Cost/Tokens/Quality). Runtime đã được kiểm chứng lại: `AppTest` render 6 subheaders và 6 metrics, không có exception (`submission/evidence/cp2-dashboard-runtime.txt`). Đã test incident: bật `python scripts/inject_incident.py --scenario rag_slow`, chạy `python scripts/load_test.py --concurrency 5`, latency trung bình mỗi request tăng từ ~1.1s lên ~2.65s (p95=2652ms, gần sát ngưỡng SLO 3000ms), sau đó tắt incident (`--disable`). Ảnh chụp được lưu ngay sau khi tắt incident nên vẫn còn phản ánh phần dữ liệu tăng cao trong cửa sổ 60 phút.
- SLO đã chọn và lý do: giữ nguyên 4 SLI trong `config/slo.yaml` — latency_p95_ms ≤ 3000 (đúng threshold dashboard), error_rate_pct ≤ 2%, daily_cost_usd ≤ 2.5, quality_score_avg ≥ 0.75 — vì đây là 4 khía cạnh trực tiếp ảnh hưởng trải nghiệm người dùng (tốc độ, độ tin cậy, chi phí vận hành, chất lượng câu trả lời).
- Alert rules và runbook: 3 alert trong `config/alert_rules.yaml`, chi tiết điều kiện/mitigation/owner trong `docs/alerts.md`; evidence: `submission/evidence/cp2-alerts-runbook.md`:
  1. `HighLatencyP95` (critical) — p95 latency > 3000ms trong 5 phút.
  2. `ElevatedErrorRate` (critical) — error rate > 2% trong 5 phút.
  3. `CostBudgetBurn` (warning) — cost tích lũy vượt tốc độ ngân sách ngày trong cửa sổ 60 phút.

## 6. Điều tra challenge

- Challenge ID: `day13-k3-observability-v1` (official incident: `rag_slow`, affected feature: `refund`, latency threshold: 2000ms).
- Triệu chứng từ metrics: 5 request chính thức; p50=3773ms, p95=3971ms và p99=3971ms, đều vượt ngưỡng 2000ms. Error rate=0.0%, quality_avg=0.86. Evidence snapshot ngay sau challenge: `submission/evidence/cp3-challenge-metrics.json`. Ảnh `submission/evidence/cp3-metrics.png` là dashboard cửa sổ 180 phút (bao gồm các request trước đó), nên p95 hiển thị 4808ms; vẫn cho thấy vi phạm SLO rõ ràng.
- Trace ID liên quan: `25b2f0c28eb0a1c41d7419475cdf85ea` (session `k3-challenge-s01`, correlation ID `req-08f44e6f`). Child span `rag_retrieve` mất 2.509s, có `rag_slow_enabled=true`; 5 trace và span tương ứng ở `submission/evidence/cp3-trace-analysis.md`, ảnh waterfall `submission/evidence/cp3-trace-waterfall.png`.
- Log line/correlation ID liên quan: control log `incident_enabled` xác nhận `rag_slow` được bật lúc 08:44:07Z; sau đó `req-08f44e6f` liên kết event `request_received` với `response_sent` latency=3971ms, feature `refund`, session `k3-challenge-s01`. Evidence log đã che PII: `submission/evidence/cp3-challenge-log-correlation.jsonl`; ảnh `submission/evidence/cp3-root-cause-log.png`.
- Root cause: incident chính thức `rag_slow` khiến `app/mock_rag.py:retrieve()` gọi `time.sleep(2.5)`. Trace khoanh vùng trực tiếp span retrieval, còn log chứng minh tất cả request `refund` bị ảnh hưởng.
- Fix action: đã tắt incident sau khi thu evidence bằng `python scripts/inject_incident.py --disable`; API health xác nhận `rag_slow=false`.
- Preventive measure: theo dõi latency retrieval theo feature, alert khi p95 vượt SLO, đặt timeout/circuit breaker cho vector store, và tiếp tục dùng correlation ID để nối Metrics → Traces → Logs.

## 7. Đóng góp cá nhân

Với mỗi thành viên, ghi rõ nhiệm vụ và link commit/PR tương ứng.

| Thành viên | Phần việc | Commit/PR | Điều đã học |
|---|---|---|---|
| Trần Quốc Hùng (2A202601683) | CP1 — correlation ID middleware, structured-log enrichment, PII scrubbing và error-rate metric; bonus cost cap, audit log, anomaly automation | [e2294ff](https://github.com/tqhung-ai/Day13-K3-Observability-BlackHair/commit/e2294ff) · [89cba40](https://github.com/tqhung-ai/Day13-K3-Observability-BlackHair/commit/89cba40) | Contextvars giúp nối log theo request; PII phải được scrub trước khi ghi file; control-plane và cost anomaly có evidence riêng. |
| Nguyễn Đức Sơn (2A202601485) | CP2 — prompt v1/v2, label promote/rollback, traces, dashboard 6 panel, SLO/alert/runbook | [771653f](https://github.com/tqhung-ai/Day13-K3-Observability-BlackHair/commit/771653f) · [61b79b3](https://github.com/tqhung-ai/Day13-K3-Observability-BlackHair/commit/61b79b3) | Prompt labels liên kết được với trace; dashboard và alert phải đo theo SLO. |
| Nguyễn Thế Anh (2A202601791) | CP3 — chạy challenge chính thức, instrumentation span retrieval, điều tra Metrics → Traces → Logs và evidence incident | [93e3b44](https://github.com/tqhung-ai/Day13-K3-Observability-BlackHair/commit/93e3b44) · [7c095a3](https://github.com/tqhung-ai/Day13-K3-Observability-BlackHair/commit/7c095a3) | Correlation ID và span retrieval cung cấp bằng chứng định vị root cause. |

## 8. Bonus: Cost optimization, audit log và anomaly automation

- **Cost optimization:** `FakeLLM` giới hạn completion bằng biến cấu hình `MAX_OUTPUT_TOKENS` (mặc định `120`). Khi bật `cost_spike`, cùng 10 request và cùng seed, chi phí giảm từ `$0.0744` xuống `$0.0190` (**-74.46%**), output tokens giảm từ `4,896` xuống `1,200` (**-75.49%**), không có request lỗi. Evidence: `submission/evidence/bonus-cost-comparison.md`, `submission/evidence/bonus-cost-before.json`, `submission/evidence/bonus-cost-after.json`, `submission/evidence/bonus-cost-before.png`, `submission/evidence/bonus-cost-after.png`. Có thể tái lập bằng `python scripts/benchmark_cost.py --max-output-tokens 10000` và `python scripts/benchmark_cost.py --max-output-tokens 120`.
- **Audit log:** `app/audit.py` ghi JSONL tách riêng tại `AUDIT_LOG_PATH` (mặc định `data/audit.jsonl`), chỉ dành cho sự kiện control-plane quan trọng. Hai endpoint incident ghi `incident_enabled`/`incident_disabled`; dữ liệu được scrub trước khi ghi. Evidence: `submission/evidence/bonus-audit.jsonl`.
- **Custom automation:** `python scripts/detect_anomalies.py` quét `data/logs.jsonl` để phát hiện PII thô, p95 latency vượt ngưỡng dashboard và error rate vượt SLO. Dùng `--fail-on-anomaly` để phù hợp CI/alert hook. Kết quả hiện tại: PII leak `0`, error rate `0.0%`, và cảnh báo latency p95 `4225ms > 3000ms`, đúng với dữ liệu incident lịch sử. Evidence: `submission/evidence/bonus-anomaly-report.json`.
