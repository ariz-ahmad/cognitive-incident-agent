# Incident 005: Brief outage turned into a 40-minute outage

**Symptom**: A 90-second network blip to a downstream service turned into a
40-minute full outage of the calling service.

**Root cause**: Clients retried failed requests immediately and without
backoff. When the downstream service came back up after the 90-second blip,
it was immediately hit with the full backlog of retried requests plus new
traffic, overloading it again before it could stabilize — a retry storm.

**Fix**: Added exponential backoff with jitter to all retry logic, and a
circuit breaker that stops retrying for a cooldown period after repeated
failures.

**Result**: Resolved. A subsequent similar network blip recovered within
under 2 minutes with no retry-storm amplification.

**Diagnostic tip**: If an outage's duration is much longer than the
triggering event's duration, suspect retry amplification — check whether
clients back off or hammer immediately after a failure.
