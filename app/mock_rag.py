from __future__ import annotations

import time
from contextlib import nullcontext

from .incidents import STATE
from .tracing import get_langfuse_client, tracing_enabled

CORPUS = {
    "refund": ["Refunds are available within 7 days with proof of purchase."],
    "monitoring": ["Metrics detect incidents, traces localize them, logs explain root cause."],
    "policy": ["Do not expose PII in logs. Use sanitized summaries only."],
}


def retrieve(message: str) -> list[str]:
    span = (
        get_langfuse_client().start_as_current_span(
            name="rag_retrieve",
            metadata={
                "rag_slow_enabled": STATE["rag_slow"],
                "tool_fail_enabled": STATE["tool_fail"],
            },
        )
        if tracing_enabled()
        else nullcontext()
    )
    with span:
        if STATE["tool_fail"]:
            raise RuntimeError("Vector store timeout")
        if STATE["rag_slow"]:
            time.sleep(2.5)
        lowered = message.lower()
        for key, docs in CORPUS.items():
            if key in lowered:
                return docs
        return ["No domain document matched. Use general fallback answer."]
