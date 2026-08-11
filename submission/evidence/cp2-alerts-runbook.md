# Alert rules and runbook evidence

Source files:

- `config/alert_rules.yaml`
- `docs/alerts.md`

Implemented symptom-based alerts:

| Alert | Severity | Condition | Runbook |
|---|---|---|---|
| HighLatencyP95 | critical | p95 `response_sent.latency_ms` > 3000ms for 5m | `docs/alerts.md#alert-1` |
| ElevatedErrorRate | critical | `request_failed / request_received` > 2% for 5m | `docs/alerts.md#alert-2` |
| CostBudgetBurn | warning | cost in 60m > 2.5 USD for 10m | `docs/alerts.md#alert-3` |

Each runbook records the user impact, initial checks through Dashboard → Langfuse
Trace → correlation-ID log, a temporary mitigation, and an accountable owner.
