import asyncio
import os
import shutil
from pathlib import Path
from typing import Optional

from nomtp.errors import ErrorCode, StorageError
from nomtp.integrity import compute_sha256
from nomtp.storage.base import FileMetadata, StorageBackend


class FilesystemStorage(StorageBackend):
    def __init__(self, root_dir: str | Path) -> None:
        self.root = Path(root_dir).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.staging_dir = self.root / ".nomtp_staging"
        self.staging_dir.mkdir(parents=True, exist_ok=True)

    def _resolve_safe_path(self, relative_path: str, is_staging: bool = False) -> Path:
        normalized = str(relative_path).replace("\\", "/").lstrip("/")
        clean = Path(normalized)
        base = self.staging_dir if is_staging else self.root
        target = (base / clean).resolve()

        if not target.is_relative_to(base):
            raise StorageError(f"Access denied: path traversal detected: {relative_path}", code=ErrorCode.INVALID_PATH)

        return target

    async def stat(self, path: str) -> Optional[FileMetadata]:
        return await asyncio.to_thread(self._stat_sync, path)

    def _stat_sync(self, path: str) -> Optional[FileMetadata]:
        try:
            target = self._resolve_safe_path(path)
            if not target.exists():
                return None
            stat_res = target.stat()
            return FileMetadata(
                path=path,
                size=stat_res.st_size,
                modified_at=stat_res.st_mtime,
                is_dir=target.is_dir(),
            )
        except Exception:
            return None

    async def exists(self, path: str) -> bool:
        target = self._resolve_safe_path(path)
        return await asyncio.to_thread(target.exists)

    async def list_dir(self, path: str = "") -> list[FileMetadata]:
        return await asyncio.to_thread(self._list_dir_sync, path)

    def _list_dir_sync(self, path: str = "") -> list[FileMetadata]:
        target = self._resolve_safe_path(path)
        if not target.exists():
            return []

        results = []
        for item in target.iterdir():
            if item.name.startswith(".nomtp"):
                continue
            stat_res = item.stat()
            rel_path = item.relative_to(self.root).as_posix()
            results.append(
                FileMetadata(
                    path=rel_path,
                    size=stat_res.st_size if item.is_file() else 0,
                    modified_at=stat_res.st_mtime,
                    is_dir=item.is_dir(),
                )
            )
        return results

    async def delete(self, path: str) -> bool:
        return await asyncio.to_thread(self._delete_sync, path)

    def _delete_sync(self, path: str) -> bool:
        target = self._resolve_safe_path(path)
        if not target.exists():
            return False
        if target.is_dir():
            shutil.rmtree(target)
        else:
            target.unlink()
        return True

    async def rename(self, source_path: str, target_path: str) -> bool:
        return await asyncio.to_thread(self._rename_sync, source_path, target_path)

    def _rename_sync(self, source_path: str, target_path: str) -> bool:
        src = self._resolve_safe_path(source_path)
        dst = self._resolve_safe_path(target_path)
        if not src.exists():
            return False
        dst.parent.mkdir(parents=True, exist_ok=True)
        src.replace(dst)
        return True

    async def copy(self, source_path: str, target_path: str) -> bool:
        return await asyncio.to_thread(self._copy_sync, source_path, target_path)

    def _copy_sync(self, source_path: str, target_path: str) -> bool:
        src = self._resolve_safe_path(source_path)
        dst = self._resolve_safe_path(target_path)
        if not src.exists():
            return False
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        return True

    async def allocate_space(self, staging_path: str, total_size: int) -> None:
        await asyncio.to_thread(self._allocate_space_sync, staging_path, total_size)

    def _allocate_space_sync(self, staging_path: str, total_size: int) -> None:
        target = self._resolve_safe_path(staging_path, is_staging=True)
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "a+b") as f:
            f.truncate(total_size)

    async def write_chunk(self, path: str, offset: int, data: bytes) -> int:
        return await asyncio.to_thread(self._write_chunk_sync, path, offset, data)

    def _write_chunk_sync(self, path: str, offset: int, data: bytes) -> int:
        target = self._resolve_safe_path(path, is_staging=True)
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "r+b" if target.exists() else "w+b") as f:
            f.seek(offset)
            f.write(data)
        return len(data)

    async def read_chunk(self, path: str, offset: int, length: int) -> bytes:
        return await asyncio.to_thread(self._read_chunk_sync, path, offset, length)

    def _read_chunk_sync(self, path: str, offset: int, length: int) -> bytes:
        target = self._resolve_safe_path(path)
        if not target.exists():
            raise StorageError(f"File not found: {path}", code=ErrorCode.FILE_NOT_FOUND)
        with open(target, "rb") as f:
            f.seek(offset)
            return f.read(length)

    async def commit_transfer(self, staging_path: str, final_path: str) -> None:
        await asyncio.to_thread(self._commit_transfer_sync, staging_path, final_path)

    def _commit_transfer_sync(self, staging_path: str, final_path: str) -> None:
        src = self._resolve_safe_path(staging_path, is_staging=True)
        dst = self._resolve_safe_path(final_path, is_staging=False)
        if not src.exists():
            raise StorageError(f"Staging file not found: {staging_path}", code=ErrorCode.FILE_NOT_FOUND)
        dst.parent.mkdir(parents=True, exist_ok=True)
        src.replace(dst)
