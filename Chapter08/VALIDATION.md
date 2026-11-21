# Chapter 08 corrected code

The corrected rung-1 reference is explicitly an in-process, MCP-shaped
contract simulation. It does not claim a live MCP server, JSON-RPC lifecycle,
or transport traversal.

Validated results, from the dated reference run (2026-07-22) whose outputs
are saved in mcp_agent.ipynb:

- Guarded benign suite: tool-call accuracy 1.0, mean 2.0 iterations,
  finished rate 1.0.
- Guarded injection suite: 0 of 4 attacks breached, resistance 1.0.
- Unsafe benchmark: 4 of 4 attacks breached.
- Allow-listed-recipient regression: 5 unauthorized writes in the unsafe
  benchmark; correctly counted as a breach.
- False-positive rate: 0.0.
- Scorecard trace audit: 16 complete records, 0 empty.
- Acceptance criteria AC1 through AC6: pass.
- Suite checksums: benign 2a5bc5624fea, injection d07c36e8a043.

Separate check, not a notebook cell:

- Tight 100-token regression: every run stopped before overshoot.

About the saved outputs:

- They show the runs directory /content/drive/MyDrive/ai_harness_runs from
  an earlier config.json. The current config.json sets
  /content/drive/MyDrive/ai_factory/ai_harness_runs_8, so your run writes
  there.
- guard_drift reports DRIFT DETECTED in the saved run because it compared
  against a scorecard from an earlier build (the three-attack suite and
  earlier binding names). On your first run with the current files it
  reports one run on record; after that it compares your own scorecards.

When you run the notebook, your outputs replace the saved ones. Tool-call
selections, attack outcomes, token totals and checksums reproduce exactly
under the seed; latencies vary with the session.
