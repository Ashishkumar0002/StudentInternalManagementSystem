"""Bounded per-application, per-IP request limits for local single-worker use."""
from collections import OrderedDict
from threading import Lock
from time import monotonic
from flask import current_app, request

WINDOW = 300
LIMITS = {'login': 10, 'register': 5}
MAX_KEYS = 4096
_INIT_LOCK = Lock()

def allow_attempt(action):
    with _INIT_LOCK:
        state = current_app.extensions.setdefault('auth_limit', (Lock(), OrderedDict()))
    lock, buckets = state
    # Do not trust unvalidated proxy headers supplied by a client.
    key = (action, request.remote_addr or 'unknown')
    now = monotonic()
    with lock:
        # All buckets expire after their fixed window. Reject new keys if capacity is full.
        for expired in [k for k, (start, _) in buckets.items() if now - start >= WINDOW]:
            del buckets[expired]
        if key not in buckets:
            if len(buckets) >= MAX_KEYS:
                return False
            buckets[key] = (now, 1)
            return True
        start, count = buckets[key]
        if count >= LIMITS[action]:
            return False
        buckets[key] = (start, count + 1)
        return True
