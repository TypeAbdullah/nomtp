import time
from typing import Optional

from nomtp.errors import ErrorCode, StorageError
from nomtp.storage.base import FileMetadata, StorageBackend


class MemoryStorage(StorageBackend):
    def __init__(self) -> None:
        self._files: dict[str, bytearray] = {}
        self._staging: dict[str, bytearray] = {}
        self._metadata: dict[str, FileMetadata] = {}

    async def stat(self, path: str) -> Optional[FileMetadata]:
        clean = path.strip("/")
        if clean in self._files:
            return FileMetadata(
                path=clean,
                size=len(self._files[clean]),
                modified_at=time.time(),
            )
        return None

    async def exists(self, path: str) -> bool:
        return path.strip("/") in self._files

    async def list_dir(self, path: str = "") -> list[FileMetadata]:
        clean = path.strip("/")
        res = []
        for p, data in self._files.items():
            if not clean or p.startswith(clean):
                res.append(FileMetadata(path=p, size=len(data), modified_at=time.time()))
        return res

    async def delete(self, path: str) -> bool:
        clean = path.strip("/")
        return self._files.pop(clean, None) is not None

    async def rename(self, source_path: str, target_path: str) -> bool:
        src = source_path.strip("/")
        dst = target_path.strip("/")
        if src in self._files:
            self._files[dst] = self._files.pop(src)
            return True
        return False

    async def copy(self, source_path: str, target_path: str) -> bool:
        src = source_path.strip("/")
        dst = target_path.strip("/")
        if src in self._files:
            self._files[dst] = bytearray(self._files[src])
            return True
        return False

    async def allocate_space(self, staging_path: str, total_size: int) -> None:
        clean = staging_path.strip("/")
        self._staging[clean] = bytearray(total_size)

    async def write_chunk(self, path: str, offset: int, data: bytes) -> int:
        clean = path.strip("/")
        if clean not in self._staging:
            self._staging[clean] = bytearray()

        buf = self._staging[clean]
        if len(buf) < offset + len(data):
            buf.extend(b"\x00" * (offset + len(data) - len(buf)))

        buf[offset : offset + len(data)] = data
        return len(data)

    async def read_chunk(self, path: str, offset: int, length: int) -> bytes:
        clean = path.strip("/")
        if clean not in self._files:
            raise StorageError(f"File not found: {path}", code=ErrorCode.FILE_NOT_FOUND)
        buf = self._files[clean]
        return bytes(buf[offset : offset + length])

    async def commit_transfer(self, staging_path: str, final_path: str) -> None:
        stg = staging_path.strip("/")
        fin = final_path.strip("/")
        if stg not in self._staging:
            raise StorageError(f"Staging file not found: {staging_path}", code=ErrorCode.FILE_NOT_FOUND)
        self._files[fin] = self._staging.pop(stg)
