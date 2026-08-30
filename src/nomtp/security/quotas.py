import asyncio
from dataclasses import dataclass
from typing import Optional

from nomtp.errors import ErrorCode, QuotaExceededError


@dataclass
class QuotaConfig:
    max_active_connections: int = 1024
    max_active_transfers: int = 128
    max_storage_bytes: int = 0
    max_transfer_size_bytes: int = 100 * 1024 * 1024 * 1024


class QuotaManager:
    def __init__(self, config: Optional[QuotaConfig] = None) -> None:
        self.config = config or QuotaConfig()
        self._active_connections = 0
        self._active_transfers = 0
        self._used_storage_bytes = 0
        self._lock = asyncio.Lock()

    async def acquire_connection(self) -> None:
        async with self._lock:
            if self.config.max_active_connections > 0 and self._active_connections >= self.config.max_active_connections:
                raise QuotaExceededError("Maximum concurrent connections exceeded")
            self._active_connections += 1

    async def release_connection(self) -> None:
        async with self._lock:
            self._active_connections = max(0, self._active_connections - 1)

    async def acquire_transfer(self, transfer_size: int = 0) -> None:
        async with self._lock:
            if self.config.max_active_transfers > 0 and self._active_transfers >= self.config.max_active_transfers:
                raise QuotaExceededError("Maximum concurrent transfers exceeded")
            if self.config.max_transfer_size_bytes > 0 and transfer_size > self.config.max_transfer_size_bytes:
                raise QuotaExceededError(f"Transfer size {transfer_size} exceeds quota {self.config.max_transfer_size_bytes}")
            if self.config.max_storage_bytes > 0 and self._used_storage_bytes + transfer_size > self.config.max_storage_bytes:
                raise QuotaExceededError("Storage quota exceeded")
            self._active_transfers += 1
            self._used_storage_bytes += transfer_size

    async def release_transfer(self, transfer_size: int = 0) -> None:
        async with self._lock:
            self._active_transfers = max(0, self._active_transfers - 1)

    @property
    def active_transfers(self) -> int:
        return self._active_transfers

    @property
    def active_connections(self) -> int:
        return self._active_connections
