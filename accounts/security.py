
from datetime import timedelta


# Account-level protection.
MAX_FAILED_LOGIN_ATTEMPTS = 5
FAILED_LOGIN_WINDOW = timedelta(minutes=15)


# Source-IP request throttling.
MAX_LOGIN_REQUESTS_PER_IP = 120
LOGIN_REQUEST_WINDOW = timedelta(minutes=5)

# Avoid generating an audit event for every rejected request.
THROTTLE_AUDIT_INTERVAL = timedelta(minutes=1)


# Security data retention.
LOGIN_ATTEMPT_RETENTION = timedelta(hours=24)
SECURITY_EVENT_RETENTION = timedelta(days=90)
RATE_LIMIT_STATE_RETENTION = timedelta(days=30)
