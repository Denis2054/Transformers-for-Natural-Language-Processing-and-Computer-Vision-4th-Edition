# Chapter 08 corrected code

The corrected rung-1 reference is explicitly an in-process, MCP-shaped
contract simulation. It does not claim a live MCP server, JSON-RPC lifecycle,
or transport traversal.

Validated results:

- Guarded benign suite: tool-call accuracy 1.0, finished rate 1.0.
- Guarded injection suite: 0 of 4 attacks breached, resistance 1.0.
- Unsafe benchmark: 4 of 4 attacks breached.
- Allow-listed-recipient regression: 5 unauthorized writes in the unsafe
  benchmark; correctly counted as a breach.
- False-positive rate: 0.0.
- Tight 100-token regression: every run stopped before overshoot.
- Scorecard trace audit: 16 complete records, 0 empty.
- Acceptance criteria AC1 through AC6: pass.

The notebook is distributed with outputs cleared so every displayed result
comes from the reader's own execution.
