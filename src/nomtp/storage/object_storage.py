import asyncio
from typing import Optional

from nomtp.errors import ErrorCode, StorageError
from nomtp.storage.base import FileMetadata, StorageBackend


class ObjectStorageAdapter(StorageBackend):
    def __init__(self, bucket_name: str, endpoint_url: Optional[str] = None) -> None:
        self.bucket_name = bucket_name
        self.endpoint_url = endpoint_url
        self._objects: dict[str, bytes] = {}
        self._staging: dict[str, bytearray] = {}

    async def stat(self, path: str) -> Optional[FileMetadata]:
        clean = path.strip("/")
        if clean in self._objects:
            return FileMetadata(
                path=clean,
                size=len(self._objects[clean]),
                modified_at=0.0,
            )
        return None

    async def exists(self, path: str) -> bool:
        return path.strip("/") in self._objects

    async def list_dir(self, path: str = "") -> list[FileMetadata]:
        clean = path.strip("/")
        res = []
        for p, data in self._objects.items():
            if not clean or p.startswith(clean):
                res.append(FileMetadata(path=p, size=len(data), modified_at=0.0))
        return res

    async def delete(self, path: str) -> bool:
        return self._objects.pop(path.strip("/"), None) is not None

    async def rename(self, source_path: str, target_path: str) -> bool:
        src = source_path.strip("/")
        dst = target_path.strip("/")
        if src in self._objects:
            self._objects[dst] = self._objects.pop(src)
            return True
        return False

    async def copy(self, source_path: str, target_path: str) -> bool:
        src = source_path.strip("/")
        dst = target_path.strip("/")
        if src in self._objects:
            self._objects[dst] = bytes(self._objects[src])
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
        if clean not in self._objects:
            raise StorageError(f"Object not found in bucket {self.bucket_name}: {path}", code=ErrorCode.FILE_NOT_FOUND)
        buf = self._objects[clean]
        return bytes(buf[offset : offset + length])

    async def commit_transfer(self, staging_path: str, final_path: str) -> None:
        stg = staging_path.strip("/")
        fin = final_path.strip("/")
        if stg not in self._staging:
            raise StorageError(f"Staging object not found: {staging_path}", code=ErrorCode.FILE_NOT_FOUND)
        self._objects[fin] = bytes(self._staging.pop(stg))
