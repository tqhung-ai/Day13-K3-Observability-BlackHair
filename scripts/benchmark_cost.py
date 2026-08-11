from __future__ import annotations

import argparse
import json
import os
import random
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the fixed sample workload with the cost_spike practice incident enabled."
    )
    parser.add_argument("--max-output-tokens", type=int, default=120)
    parser.add_argument("--seed", type=int, default=20260811)
    args = parser.parse_args()
    if args.max_output_tokens < 1:
        parser.error("--max-output-tokens must be at least 1")

    # This must happen before importing app.main, which constructs LabAgent/FakeLLM.
    os.environ["MAX_OUTPUT_TOKENS"] = str(args.max_output_tokens)

    from fastapi.testclient import TestClient

    from app.main import app

    payloads = [
        json.loads(line)
        for line in (REPO_ROOT / "data" / "sample_queries.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    random.seed(args.seed)

    with TestClient(app) as client:
        client.post("/incidents/cost_spike/enable").raise_for_status()
        try:
            statuses = [client.post("/chat", json=payload).status_code for payload in payloads]
            metrics = client.get("/metrics").json()
        finally:
            client.post("/incidents/cost_spike/disable").raise_for_status()

    print(
        json.dumps(
            {
                "scenario": "cost_spike",
                "seed": args.seed,
                "max_output_tokens": args.max_output_tokens,
                "requests": len(payloads),
                "all_status_200": all(status == 200 for status in statuses),
                "statuses": statuses,
                "total_cost_usd": metrics["total_cost_usd"],
                "tokens_out_total": metrics["tokens_out_total"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
