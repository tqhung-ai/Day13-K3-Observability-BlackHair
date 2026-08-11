# Cost optimization evidence

Workload: the 10 records in `data/sample_queries.jsonl`, fixed random seed `20260811`, with the `cost_spike` incident enabled for the whole run. Both runs returned HTTP 200 for all 10 requests.

| Run | Output-token limit | Total output tokens | Total cost (USD) |
|---|---:|---:|---:|
| Before | 10,000 (effectively uncapped) | 4,896 | 0.0744 |
| After | 120 | 1,200 | 0.0190 |

The output-token limit reduces output tokens by **75.49%** and estimated total cost by **74.46%**. The source outputs are [before](bonus-cost-before.json) and [after](bonus-cost-after.json). Reproduce with:

```powershell
python scripts/benchmark_cost.py --max-output-tokens 10000
python scripts/benchmark_cost.py --max-output-tokens 120
```

For a visual submission artifact, capture the JSON result printed by each of the two commands above and save the two screenshots in this directory; the JSON files are the immutable numeric source for those captures.
