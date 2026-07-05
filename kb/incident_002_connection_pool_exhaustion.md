# Incident 002: Deployment pipeline fails intermittently, only under high traffic

**Symptom**: The deployment pipeline's API calls fail intermittently, but
*only* during high-traffic periods. The failures present as timeouts in the
client logs.

**First (incorrect) hypothesis**: Timeout thresholds were too low, same as
incident 001. Client timeout was increased from 5s to 30s.

**Outcome of that fix**: Did NOT resolve the issue. Failures continued at the
same rate during high-traffic windows.

**Actual root cause**: Connection pool exhaustion. The HTTP client's
connection pool was sized at 10 concurrent connections. Under high traffic,
all 10 connections were in use, and new requests queued waiting for a free
connection. Once a request had queued long enough, it hit the client's
overall request timeout and failed — which looks identical to a slow-server
timeout in the logs, but is actually a queuing/starvation problem, not a
latency problem.

**Why increasing the timeout doesn't help**: A longer timeout just makes
queued requests wait longer before failing; it does not create more
connections. The queue backs up regardless of the timeout value once
concurrent demand exceeds pool size.

**Fix**: Increased the connection pool size from 10 to 50, and added a
pool-wait-time metric so this class of issue is visible directly next time
(distinguishing "waiting for a connection" from "waiting for a slow
response").

**Result**: Resolved. Failures during high-traffic periods dropped to zero
after the pool size increase.

**Diagnostic tip**: If a timeout-shaped failure only happens under load, and
increasing the timeout doesn't help, suspect pool/queue exhaustion rather
than raw latency. Check pool-wait-time metrics before touching timeout
values again.
