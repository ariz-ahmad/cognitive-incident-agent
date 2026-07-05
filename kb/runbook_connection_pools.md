# Runbook: Diagnosing connection-pool-shaped failures

Use this checklist when failures look timeout-shaped but only appear under
load.

1. Check pool-wait-time metrics first, before touching timeout values.
   High pool-wait-time with low downstream latency means requests are
   queuing for a connection, not waiting on a slow server.
2. Compare failure rate against concurrent request count, not just total
   request count. Pool exhaustion correlates with concurrency, not volume.
3. If pool-wait-time is low and downstream latency is genuinely high,
   that's a real slow-dependency problem — timeout tuning is appropriate
   there (see incident 001).
4. If pool-wait-time is high, increase pool size and re-measure. Do not
   increase timeout as a first response to a load-correlated failure —
   see incident 002 for why that doesn't work.
