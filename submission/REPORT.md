# Báo cáo Day 13 Observability

## 1. Thông tin nhóm

- Tên nhóm: BlackHair
- Repository URL: https://github.com/tqhung-ai/Day13-K3-Observability-BlackHair
- Commit SHA cuối: (chưa commit)
- Thành viên và vai trò:
  - Trần Quốc Hùng — Checkpoint 1: Logging & PII
  - Nguyễn Đức Sơn — Checkpoint 2: Metrics, traces & dashboard
  - Nguyễn Thế Anh — Checkpoint 3: Challenge investigation

## 2. Kết quả kỹ thuật

- Điểm `validate_logs.py`: 100/100
- Tổng số traces: 10+ (chờ Langfuse keys để xác nhận)
- Số PII leak còn lại: 0
- Link/đường dẫn dashboard: (điền sau khi dựng dashboard)

## 3. Logging và tracing

- Evidence correlation ID: `data/logs.jsonl` có 17 unique correlation IDs (req-xxxxx)
- Evidence PII redaction: email, phone, credit card đã được redact trong log
- Evidence trace waterfall: (chờ Langfuse keys)
- Giải thích một span đáng chú ý: (chờ Langfuse keys)

## 4. Prompt versioning

- Prompt name: day13-chat
- Version/label baseline: v1 với label `production`
- Version/label candidate: v2 với label `candidate`
- Trace ID của mỗi version: (chờ Langfuse keys)
- Bằng chứng đổi label hoặc rollback prompt: (chờ Langfuse keys)

### Hướng dẫn setup Langfuse

1. Lấy Langfuse keys từ Lab Coach hoặc đăng ký tại https://cloud.langfuse.com
2. Điền vào file `.env`:
   ```
   LANGFUSE_PUBLIC_KEY=pk-lf-...
   LANGFUSE_SECRET_KEY=sk-lf-...
   LANGFUSE_HOST=https://cloud.langfuse.com
   ```
3. Tạo prompt `day13-chat` trên Langfuse với template:
   ```
   Feature={{feature}}
   Docs={{docs}}
   Question={{message}}
   ```
4. Tạo version 1, gắn labels `baseline` và `production`
5. Tạo version 2 với thay đổi nhỏ, gắn label `candidate`
6. Chạy lại load test với `LANGFUSE_PROMPT_LABEL=baseline` và `candidate`
7. Mở trace trên Langfuse để kiểm tra metadata

## 5. Dashboard, SLO và alerts

- Kết quả `validate_dashboard.py`: HỢP LỆ: 6/6 panel
- Evidence dashboard: (chụp ảnh sau khi dựng)
- SLO đã chọn và lý do:
  - Latency P95 ≤ 3000ms (đảm bảo trải nghiệm người dùng)
  - Error rate ≤ 2% (duy trì độ tin cậy)
  - Quality score ≥ 0.75 (đảm bảo chất lượng trả lời)
- Alert rules và runbook: đã hoàn thiện trong `config/alert_rules.yaml`
  - `high_latency_p95`: P95 > 3000ms trong 5 phút → warning
  - `high_error_rate`: error rate > 2% trong 3 phút → critical
  - `low_quality_score`: quality avg < 0.75 trong 10 phút → warning

## 6. Điều tra challenge

- Challenge ID: day13-k3-observability-v1
- Triệu chứng từ metrics: 
  - Latency P95 tăng từ ~150ms lên ~2651ms (vượt ngưỡng 2000ms)
  - Traffic: 5 requests
  - Error rate: 0%
  - Quality avg: 0.86
- Trace ID liên quan: (chờ Langfuse keys để có trace ID thật)
- Log line/correlation ID liên quan:
  - `req-14460f2e`: latency 10628.7ms, feature=refund
  - `req-7e694ee0`: latency 13284.1ms, feature=refund
  - `req-5ecc4524`: latency 13285.4ms, feature=refund
  - `req-3ff62db4`: latency 13284.2ms, feature=refund
  - `req-b133773d`: latency 13285.7ms, feature=refund
- Root cause: Incident `rag_slow` đã được bật, thêm 2.5s delay vào hàm `retrieve()` trong `app/mock_rag.py`. Tất cả request feature=refund đều bị ảnh hưởng vì trigger từ khóa "refund" trong message.
- Fix action: Tắt incident bằng `python scripts/inject_incident.py --scenario rag_slow --disable`
- Preventive measure: 
  - Thêm monitoring cho latency P95 của từng feature
  - Cảnh báo khi RAG retrieval time vượt ngưỡng
  - Có circuit breaker cho vector store

## 7. Đóng góp cá nhân

Với mỗi thành viên, ghi rõ nhiệm vụ và link commit/PR tương ứng.

| Thành viên | Phần việc | Commit/PR | Điều đã học |
|---|---|---|---|
| Trần Quốc Hùng | Checkpoint 1 — Logging & PII: correlation ID, PII scrubbing, log enrichment | (điền sau khi commit) | Hiểu cách structlog contextvars hoạt động, cách scrub PII trước khi ghi log |
| Nguyễn Đức Sơn | Checkpoint 2 — Metrics, traces & dashboard: alert rules, dashboard contract, SLO | (điền sau khi commit) | Hiểu cách thiết kế alert dựa trên SLO, cách validate dashboard contract |
| Nguyễn Thế Anh | Checkpoint 3 — Challenge: chạy incident, điều tra root cause, fix & preventive | (điền sau khi commit) | Hiểu luồng Metrics → Traces → Logs để tìm root cause |
