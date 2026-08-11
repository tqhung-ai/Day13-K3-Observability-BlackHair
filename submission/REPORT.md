# Báo cáo Day 13 Observability

## 1. Thông tin nhóm

- Tên nhóm:
- Repository URL: https://github.com/tqhung-ai/Day13-K3-Observability-BlackHair
- Commit SHA cuối:
- Thành viên và vai trò:
  - Nguyễn Đức Sơn (MSSV 2A202601485) — Tracing & Prompt Version (CP2: traces, prompt v1/v2, label/rollback, dashboard, SLO & alert)

## 2. Kết quả kỹ thuật

- Điểm `validate_logs.py`: 30/100
- Điểm sau CP1: 100/100 — `submission/evidence/cp1-validator-100.png`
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
- Alert rules và runbook: 3 alert trong `config/alert_rules.yaml`, chi tiết điều kiện/mitigation/owner trong `docs/alerts.md`:
  1. `HighLatencyP95` (critical) — p95 latency > 3000ms trong 5 phút.
  2. `ElevatedErrorRate` (critical) — error rate > 2% trong 5 phút.
  3. `CostBudgetBurn` (warning) — cost tích lũy vượt tốc độ ngân sách ngày trong cửa sổ 60 phút.

## 6. Điều tra challenge

- Challenge ID:
- Triệu chứng từ metrics:
- Trace ID liên quan:
- Log line/correlation ID liên quan:
- Root cause:
- Fix action:
- Preventive measure:

## 7. Đóng góp cá nhân

Với mỗi thành viên, ghi rõ nhiệm vụ và link commit/PR tương ứng.

| Thành viên | Phần việc | Commit/PR | Điều đã học |
|---|---|---|---|
| Nguyễn Đức Sơn (2A202601485) | CP2 — tạo prompt `day13-chat` v1/v2 trên Langfuse, chạy so sánh label baseline/candidate, promote + rollback label `production`, sinh ≥10 trace có metadata, xây dashboard Streamlit 6 panel từ `data/logs.jsonl`, test runtime bằng incident `rag_slow`, viết SLO/alert runbook (`docs/alerts.md`, `config/alert_rules.yaml`) | (điền commit SHA sau khi commit) | Cách Langfuse quản lý prompt version/label qua SDK (`create_prompt`, `update_prompt`), sự khác biệt giữa latency đo phía client (round-trip) và latency đo phía server (log), và cách đọc percentile/threshold để đánh giá SLO. |
