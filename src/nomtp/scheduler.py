import asyncio
import time
from typing import Optional

from nomtp.streams import StreamPriority


class TokenBucketRateLimiter:
    def __init__(self, rate_bytes_per_sec: float, burst_bytes: Optional[float] = None) -> None:
        self.rate = rate_bytes_per_sec
        self.capacity = burst_bytes if burst_bytes is not None else max(rate_bytes_per_sec, 64 * 1024)
        self.tokens = self.capacity
        self.last_update = time.monotonic()
        self._lock = asyncio.Lock()

    async def acquire(self, amount: int) -> None:
        if self.rate <= 0:
            return

        while True:
            async with self._lock:
                now = time.monotonic()
                elapsed = now - self.last_update
                self.last_update = now
                self.tokens = min(self.capacity, self.tokens + elapsed * self.rate)

                if self.tokens >= amount:
                    self.tokens -= amount
                    return

                needed = amount - self.tokens
                wait_time = needed / self.rate

            await asyncio.sleep(min(wait_time, 0.1))


class PriorityTransferScheduler:
    def __init__(self, max_concurrent_transfers: int = 8, global_rate_limit_bytes_sec: float = 0.0) -> None:
        self.max_concurrent_transfers = max_concurrent_transfers
        self.limiter = TokenBucketRateLimiter(global_rate_limit_bytes_sec) if global_rate_limit_bytes_sec > 0 else None
        self._semaphore = asyncio.Semaphore(max_concurrent_transfers)

    async def throttle(self, bytes_count: int) -> None:
        if self.limiter:
            await self.limiter.acquire(bytes_count)

    @property
    def semaphore(self) -> asyncio.Semaphore:
        return self._semaphore
