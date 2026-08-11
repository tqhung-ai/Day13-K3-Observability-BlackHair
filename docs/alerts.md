# Template Alert và Runbook

Mỗi alert phải dựa trên triệu chứng người dùng hoặc SLO, không dựa trực tiếp vào tên implementation nội bộ.

## Alert 1

- Tên: HighLatencyP95
- Severity: critical
- SLI/SLO liên quan: `latency_p95_ms` trong `config/slo.yaml` (objective ≤ 3000 ms, target 99.5%)
- Điều kiện và thời gian duy trì: p95 latency của `response_sent` vượt 3000 ms, duy trì liên tục ≥ 5 phút
- Ảnh hưởng tới người dùng: câu trả lời chậm rõ rệt, người dùng có thể timeout hoặc bỏ phiên chat giữa chừng
- Ba bước kiểm tra đầu tiên:
  1. Mở panel Latency trên dashboard, xác nhận p95/p99 và thời điểm bắt đầu tăng.
  2. Mở Langfuse Traces, lọc theo khoảng thời gian đó, tìm trace có span/generation chậm nhất.
  3. Lấy `correlation_id` từ trace, grep trong `data/logs.jsonl` để xem log chi tiết (feature, docs retrieved, incident flag).
- Mitigation tạm thời: bật lại giới hạn concurrency của load test/upstream, hoặc tắt incident practice nếu đang bật (`python scripts/inject_incident.py --scenario rag_slow --disable`); nếu do RAG chậm thật, tạm thời giảm số doc retrieve.
- Owner: Dashboard, SLO & Alert (on-call)

## Alert 2

- Tên: ElevatedErrorRate
- Severity: critical
- SLI/SLO liên quan: `error_rate_pct` trong `config/slo.yaml` (objective ≤ 2%, target 99.0%)
- Điều kiện và thời gian duy trì: tỉ lệ `request_failed` / `request_received` vượt 2%, duy trì liên tục ≥ 5 phút
- Ảnh hưởng tới người dùng: một phần yêu cầu trả về lỗi (HTTP 500), người dùng phải thử lại hoặc mất câu trả lời
- Ba bước kiểm tra đầu tiên:
  1. Mở panel Errors, xem breakdown `error_type` để biết nhóm lỗi chiếm đa số.
  2. Tra log `request_failed` gần nhất trong `data/logs.jsonl`, đọc `payload.detail` và `correlation_id` tương ứng.
  3. Mở trace cùng `correlation_id` trên Langfuse để xem bước nào trong pipeline (retrieve/prompt/LLM) ném exception.
- Mitigation tạm thời: rollback prompt/label về version ổn định gần nhất nếu lỗi xuất hiện ngay sau khi đổi prompt; nếu do dependency ngoài (Langfuse) lỗi, xác nhận app vẫn fallback local đúng cách.
- Owner: Incident, Report & Demo (on-call)

## Alert 3

- Tên: CostBudgetBurn
- Severity: warning
- SLI/SLO liên quan: `daily_cost_usd` trong `config/slo.yaml` (objective ≤ 2.5 USD/ngày, target 100%)
- Điều kiện và thời gian duy trì: tổng `cost_usd` cộng dồn trong cửa sổ 60 phút vượt quá tốc độ tiêu ngân sách dự kiến (ví dụ > 2.5 USD trong 1 giờ, tương đương vượt ngân sách ngày chỉ trong 1 giờ), duy trì ≥ 10 phút
- Ảnh hưởng tới người dùng: không ảnh hưởng trực tiếp ngay lập tức, nhưng báo hiệu rủi ro vượt ngân sách vận hành hoặc traffic/token bất thường (có thể do lỗi retry loop)
- Ba bước kiểm tra đầu tiên:
  1. Mở panel Cost và Tokens, so sánh tokens_in/out hiện tại với baseline để tìm bất thường.
  2. Kiểm tra panel Traffic xem có tăng đột biến số request (retry loop, load test quên tắt) không.
  3. Lọc log theo `feature`/`session_id` để tìm phiên tiêu tốn token bất thường.
- Mitigation tạm thời: tạm dừng load test hoặc job tự động đang chạy; giới hạn concurrency; nếu do prompt v2 dài hơn làm tăng token, cân nhắc rollback label `production`.
- Owner: Dashboard, SLO & Alert (on-call)
