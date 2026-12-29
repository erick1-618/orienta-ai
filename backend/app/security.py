from collections import deque
import threading
import time
from fastapi import HTTPException, Request


def _is_trusted_proxy(ip: str | None) -> bool:
    if not ip:
        return False
    return (
        ip in ("127.0.0.1", "::1")
        or ip.startswith("172.")
        or ip.startswith("10.")
        or ip.startswith("192.168.")
    )


def get_client_ip(request: Request) -> str:
    remote_ip = request.client.host if request.client else "0.0.0.0"
    if not _is_trusted_proxy(remote_ip):
        return remote_ip

    real_ip = request.headers.get("x-real-ip")
    if real_ip and real_ip.strip():
        return real_ip.strip()

    xff = request.headers.get("x-forwarded-for")
    if xff and xff.strip():
        parts = [p.strip() for p in xff.split(",") if p.strip()]
        for candidate in reversed(parts):
            if not _is_trusted_proxy(candidate):
                return candidate

    return remote_ip


class SlidingWindowRateLimiter:
    def __init__(self, max_requests: int, window_seconds: int, max_keys: int = 10_000):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.max_keys = max_keys
        self._buckets: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, key: str) -> None:
        now = time.monotonic()
        cutoff = now - self.window_seconds

        with self._lock:
            if len(self._buckets) >= self.max_keys and key not in self._buckets:
                self._prune_all(cutoff)
                if len(self._buckets) >= self.max_keys:
                    raise HTTPException(429, "Muitas requisições. Tente novamente em instantes.")

            bucket = self._buckets.setdefault(key, deque())
            while bucket and bucket[0] < cutoff:
                bucket.popleft()

            if len(bucket) >= self.max_requests:
                raise HTTPException(
                    429,
                    "Limite de requisições atingido. Aguarde um momento e tente novamente.",
                )

            bucket.append(now)

    def _prune_all(self, cutoff: float) -> None:
        stale = []
        for k, dq in self._buckets.items():
            while dq and dq[0] < cutoff:
                dq.popleft()
            if not dq:
                stale.append(k)
        for k in stale:
            del self._buckets[k]


class AdminBruteForceProtector:
    def __init__(
        self,
        max_failures: int = 5,
        window_seconds: int = 600,
        lock_seconds: int = 900,
        max_keys: int = 10_000,
    ):
        self.max_failures = max_failures
        self.window_seconds = window_seconds
        self.lock_seconds = lock_seconds
        self.max_keys = max_keys
        self._failures: dict[str, deque[float]] = {}
        self._blocked: dict[str, float] = {}
        self._lock = threading.Lock()

    def check_blocked(self, ip: str) -> None:
        now = time.monotonic()
        with self._lock:
            until = self._blocked.get(ip)
            if until is not None:
                if now < until:
                    raise HTTPException(
                        429,
                        "Muitas tentativas inválidas. Tente novamente mais tarde.",
                    )
                del self._blocked[ip]
                self._failures.pop(ip, None)

    def record_failure(self, ip: str) -> None:
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            if len(self._failures) >= self.max_keys and ip not in self._failures:
                self._failures.clear()
            dq = self._failures.setdefault(ip, deque())
            while dq and dq[0] < cutoff:
                dq.popleft()
            dq.append(now)
            if len(dq) >= self.max_failures:
                self._blocked[ip] = now + self.lock_seconds
                self._failures.pop(ip, None)
                raise HTTPException(
                    429,
                    "Muitas tentativas inválidas. Acesso temporariamente bloqueado.",
                )

    def record_success(self, ip: str) -> None:
        with self._lock:
            self._failures.pop(ip, None)


comparar_rate_limiter = SlidingWindowRateLimiter(max_requests=10, window_seconds=60)
admin_brute_force = AdminBruteForceProtector(max_failures=5, window_seconds=600, lock_seconds=900)


def rate_limit_comparar(request: Request) -> None:
    comparar_rate_limiter.check(get_client_ip(request))
