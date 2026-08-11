# CP3 investigation: `day13-k3-observability-v1`

1. **Metrics:** five official `refund` requests produced p95 latency of 3971ms,
   exceeding the challenge threshold of 2000ms. Error rate stayed at 0.0%.
2. **Trace:** the trace for `req-08f44e6f` contains a 2.509s `rag_retrieve`
   span with `rag_slow_enabled=true`.
3. **Logs:** the matching `response_sent` event has latency 3971ms and the same
   correlation ID, session, feature, and sanitized request context.
4. **Root cause:** `app/mock_rag.py` sleeps for 2.5 seconds in `retrieve()`
   whenever the official `rag_slow` incident is enabled.
5. **Mitigation:** the incident was disabled with
   `python scripts/inject_incident.py --disable` after evidence capture.
6. **Prevention:** alert on feature-level retrieval latency, set a retrieval
   timeout/circuit breaker for the vector store, and retain the trace-to-log
   correlation ID workflow for future incidents.
