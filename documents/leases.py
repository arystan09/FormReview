"""Short renewable leases. A token alone never authorizes publication after expiry."""

import threading
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import timedelta
from typing import Any

from django.db import DatabaseError, close_old_connections
from django.utils import timezone

LEASE_SECONDS = 30


@contextmanager
def heartbeat(model: Any, pk: object, token: uuid.UUID) -> Iterator[None]:
    stopped = threading.Event()
    started = time.monotonic()

    def renew() -> None:
        close_old_connections()
        try:
            while not stopped.wait(5):
                if time.monotonic() - started >= 60:
                    return
                now = timezone.now()
                if not model.objects.filter(
                    pk=pk, status="running", lease_token=token, lease_until__gt=now
                ).update(heartbeat_at=now, lease_until=now + timedelta(seconds=LEASE_SECONDS)):
                    return
        except DatabaseError:
            # Loss of the database cannot extend authority; publication rechecks expiry.
            return
        finally:
            close_old_connections()

    thread = threading.Thread(target=renew, daemon=True)
    thread.start()
    try:
        yield
    finally:
        stopped.set()
        thread.join(timeout=1)
