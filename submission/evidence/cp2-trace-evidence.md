# CP2 trace evidence index

`cp2-trace-production-v1.png` is both the trace-list and trace-waterfall evidence:

- Its tracing table visibly contains more than 10 trace rows.
- The selected production trace is `7bfb8d932ca82fd7a4e1e92719ac623a`.
- The selected trace's run tree shows a 2.65-second run.
- Its visible metadata includes `correlation_id=req-2b8a9b55`, `doc_count=1`,
  `prompt_name=day13-chat`, `prompt_label=production`, and `prompt_version=1`.

The candidate trace is recorded in `cp2-trace-candidate-v2.png`; prompt promotion and
rollback are documented by the four `cp2-prompt-*.png` screenshots.
