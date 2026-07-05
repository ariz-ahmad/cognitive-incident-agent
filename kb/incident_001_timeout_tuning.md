# Incident 001: API request timeouts under moderate load

**Symptom**: API requests to the payments service occasionally timed out
during normal business hours, roughly 1-2% of requests.

**Root cause**: The default HTTP client timeout (5s) was too aggressive for a
downstream call that legitimately takes 8-12s under moderate load (a slow
report-generation endpoint).

**Fix**: Increased the client timeout from 5s to 30s for calls to that
endpoint specifically.

**Result**: Resolved. Timeout-related errors dropped to near zero during
normal and moderate-load periods.

**Scope note**: This fix addresses slow *individual* requests. It does not
address failures that only appear under high concurrent load — see incident
002 if timeout increases don't resolve a load-correlated failure pattern.
