"""SECFIX15b M11: an in-process sliding-window counter (one per limit). Thread-safe, bounded memory."""
import threading


class SlidingWindow:
    """At most ``limit`` hits per ``window`` seconds per key. A refused hit is not counted."""

    def __init__(self, limit, window, max_keys=20000):
        self.limit, self.window, self.max_keys = int(limit), float(window), int(max_keys)
        self._hits = {}
        self._lock = threading.Lock()

    def hit(self, key, now):
        """True = allowed (and counted); False = over the limit."""
        cutoff = now - self.window
        with self._lock:
            hits = [t for t in self._hits.get(key, ()) if t > cutoff]
            if len(hits) >= self.limit:
                self._hits[key] = hits
                return False
            hits.append(now)
            self._hits[key] = hits
            if len(self._hits) > self.max_keys:
                for k in [k for k, v in self._hits.items() if not v or v[-1] <= cutoff]:
                    self._hits.pop(k, None)
            return True

    def clear(self):
        with self._lock:
            self._hits.clear()
