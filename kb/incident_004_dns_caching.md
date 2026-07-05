# Incident 004: Connection errors to a service for several minutes after failover

**Symptom**: After a database failover to a replica, application servers
continued trying to connect to the old primary's IP for 3-5 minutes, causing
connection refused errors.

**Root cause**: Application-level DNS caching held the old primary's IP
address well past the DNS record's actual TTL, because the HTTP client
library cached resolved addresses independently of the OS resolver and
ignored the record TTL.

**Fix**: Configured the client's internal DNS cache TTL to match (not
exceed) the DNS record TTL, and added a forced re-resolve on connection
error as a safety net.

**Result**: Resolved. Post-failover connection errors now clear within
seconds instead of minutes.

**Diagnostic tip**: If errors point at an old/retired host after a failover
or IP change, suspect client-side DNS caching before suspecting the failover
process itself.
