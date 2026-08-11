# CP1 screenshot evidence to capture

Take and save these two PNG screenshots in this folder before submitting:

1. `cp1-validator-100.png`: a terminal showing `python scripts/validate_logs.py` and `Estimated Score: 100/100`.
2. `cp1-correlation-redaction.png`: a terminal showing a log record with both `correlation_id: "req-..."` and a `[REDACTED_...]` value.

Suggested PowerShell commands:

```powershell
python scripts/validate_logs.py
Select-String -Path data/logs.jsonl -Pattern 'REDACTED' | Select-Object -First 1
```

The text artifacts `cp1-validation.txt` and `cp1-log-sample.jsonl` preserve the same command output and log sample in machine-readable form.
