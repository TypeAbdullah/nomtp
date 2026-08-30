import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Optional

from nomtp.chunking import ChunkDescriptor, generate_chunk_descriptors
from nomtp.errors import ErrorCode, TransferError
from nomtp.integrity import IncrementalHasher, MerkleTree
from nomtp.resume import ChunkMap


class TransferState(str, Enum):
    CREATED = "CREATED"
    INITIALIZING = "INITIALIZING"
    TRANSFERRING = "TRANSFERRING"
    PAUSED = "PAUSED"
    RESUMING = "RESUMING"
    VERIFYING = "VERIFYING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"


class TransferType(str, Enum):
    UPLOAD = "UPLOAD"
    DOWNLOAD = "DOWNLOAD"
    STREAM = "STREAM"


@dataclass
class TransferProgress:
    transfer_id: uuid.UUID
    state: TransferState
    total_bytes: int
    bytes_transferred: int
    total_chunks: int
    chunks_transferred: int
    speed_bytes_sec: float = 0.0
    elapsed_sec: float = 0.0
    estimated_remaining_sec: Optional[float] = None


@dataclass
class TransferContext:
    transfer_id: uuid.UUID
    transfer_type: TransferType
    local_path: str
    remote_path: str
    total_size: int
    chunk_size: int
    state: TransferState = TransferState.CREATED
    chunk_map: Optional[ChunkMap] = None
    descriptors: list[ChunkDescriptor] = field(default_factory=list)
    content_hash: str = ""
    merkle_root: str = ""
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    bytes_transferred: int = 0
    error_message: Optional[str] = None
    error_code: Optional[ErrorCode] = None
    progress_callback: Optional[Callable[[TransferProgress], None]] = None

    def __post_init__(self) -> None:
        if not self.descriptors and self.total_size >= 0 and self.chunk_size > 0:
            self.descriptors = generate_chunk_descriptors(self.total_size, self.chunk_size)
            if self.chunk_map is None:
                self.chunk_map = ChunkMap(total_chunks=len(self.descriptors))

    def update_state(self, new_state: TransferState, error_message: Optional[str] = None, error_code: Optional[ErrorCode] = None) -> None:
        self.state = new_state
        self.updated_at = time.time()
        if error_message:
            self.error_message = error_message
        if error_code:
            self.error_code = error_code
        if new_state == TransferState.TRANSFERRING and self.started_at is None:
            self.started_at = time.time()
        elif new_state in (TransferState.COMPLETED, TransferState.FAILED, TransferState.CANCELLED):
            self.completed_at = time.time()
        self.notify_progress()

    def mark_chunk_done(self, chunk_index: int, chunk_bytes: int) -> None:
        if self.chunk_map and not self.chunk_map.is_received(chunk_index):
            self.chunk_map.mark_received(chunk_index)
            self.bytes_transferred += chunk_bytes
            self.updated_at = time.time()
            self.notify_progress()

    def get_progress(self) -> TransferProgress:
        now = time.time()
        elapsed = (now - self.started_at) if self.started_at else 0.0
        speed = (self.bytes_transferred / elapsed) if elapsed > 0.05 else 0.0
        remaining_bytes = max(0, self.total_size - self.bytes_transferred)
        est_remaining = (remaining_bytes / speed) if speed > 0 else None
        chunks_done = self.chunk_map.received_count if self.chunk_map else 0
        total_chunks = len(self.descriptors) if self.descriptors else 0

        return TransferProgress(
            transfer_id=self.transfer_id,
            state=self.state,
            total_bytes=self.total_size,
            bytes_transferred=self.bytes_transferred,
            total_chunks=total_chunks,
            chunks_transferred=chunks_done,
            speed_bytes_sec=speed,
            elapsed_sec=elapsed,
            estimated_remaining_sec=est_remaining,
        )

    def notify_progress(self) -> None:
        if self.progress_callback:
            try:
                self.progress_callback(self.get_progress())
            except Exception:
                pass
