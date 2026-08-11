from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .pii import scrub_text


def write_audit_event(event: str, **details: Any) -> None:
    """Append security-relevant control-plane events to the isolated audit log."""
    record = {
        "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "event": scrub_text(event),
        "details": {
            key: scrub_text(value) if isinstance(value, str) else value
            for key, value in details.items()
        },
    }
    audit_path = Path(os.getenv("AUDIT_LOG_PATH", "data/audit.jsonl"))
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    with audit_path.open("a", encoding="utf-8") as audit_file:
        audit_file.write(json.dumps(record, ensure_ascii=False) + "\n")
