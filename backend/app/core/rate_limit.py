from __future__ import annotations

import threading
import time


class FixedWindowRateLimiter:
    def __init__(self, limit: int, max_clients: int = 10_000) -> None:
        self._limit = limit
        self._max_clients = max_clients
        self._windows: dict[str, tuple[int, int]] = {}
        self._lock = threading.Lock()
        self._last_cleanup_window = -1

    def check(self, key: str) -> tuple[bool, int, int]:
        current_time = time.monotonic()
        current_window = int(current_time // 60)
        retry_after = max(1, int(60 - current_time % 60))
        with self._lock:
            if current_window != self._last_cleanup_window:
                self._windows = {
                    client: bucket
                    for client, bucket in self._windows.items()
                    if bucket[0] == current_window
                }
                self._last_cleanup_window = current_window
            previous = self._windows.get(key)
            if previous is None:
                if len(self._windows) >= self._max_clients:
                    return False, 0, retry_after
                self._windows[key] = (current_window, 1)
                return True, self._limit - 1, retry_after
            window, count = previous
            if window != current_window:
                self._windows[key] = (current_window, 1)
                return True, self._limit - 1, retry_after
            if count >= self._limit:
                return False, 0, retry_after
            self._windows[key] = (window, count + 1)
            return True, self._limit - count - 1, retry_after
