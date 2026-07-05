# Incident 003: Traffic spike every hour on the hour

**Symptom**: CPU and request latency spiked sharply every hour, exactly on
the hour, then recovered within a couple of minutes.

**Root cause**: A shared cache TTL was set to exactly 3600 seconds and most
cache keys had been populated around the same deploy time, so they all
expired simultaneously. Every client request during that window missed the
cache at once and hit the origin database directly — a "thundering herd."

**Fix**: Added jitter to cache TTLs (3600s +/- random 0-300s) so expirations
spread out over a window instead of aligning.

**Result**: Resolved. Hourly spike pattern disappeared; latency stayed flat
across cache expirations.

**Diagnostic tip**: A failure pattern that recurs on a fixed schedule (every
hour, every N minutes) is a strong signal of synchronized cache expiration or
a cron-like job, not a capacity problem.
