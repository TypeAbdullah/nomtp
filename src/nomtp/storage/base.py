import abc
from dataclasses import dataclass
from typing import AsyncIterator, Optional


@dataclass(slots=True)
class FileMetadata:
    path: str
    size: int
    modified_at: float
    is_dir: bool = False
    content_hash: str = ""
    mime_type: str = "application/octet-stream"


class StorageBackend(abc.ABC):
    @abc.abstractmethod
    async def stat(self, path: str) -> Optional[FileMetadata]:
        pass

    @abc.abstractmethod
    async def exists(self, path: str) -> bool:
        pass

    @abc.abstractmethod
    async def list_dir(self, path: str = "") -> list[FileMetadata]:
        pass

    @abc.abstractmethod
    async def delete(self, path: str) -> bool:
        pass

    @abc.abstractmethod
    async def rename(self, source_path: str, target_path: str) -> bool:
        pass

    @abc.abstractmethod
    async def copy(self, source_path: str, target_path: str) -> bool:
        pass

    @abc.abstractmethod
    async def write_chunk(self, path: str, offset: int, data: bytes) -> int:
        pass

    @abc.abstractmethod
    async def read_chunk(self, path: str, offset: int, length: int) -> bytes:
        pass

    @abc.abstractmethod
    async def commit_transfer(self, staging_path: str, final_path: str) -> None:
        pass

    @abc.abstractmethod
    async def allocate_space(self, staging_path: str, total_size: int) -> None:
        pass
