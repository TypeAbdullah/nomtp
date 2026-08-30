import json
import os
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Optional, Sequence


@dataclass
class TransferJournalState:
    transfer_id: str
    transfer_type: str
    local_path: str
    remote_path: str
    total_size: int
    chunk_size: int
    total_chunks: int
    received_chunks: list[int] = field(default_factory=list)
    content_hash: str = ""
    merkle_root: str = ""
    created_at: float = 0.0
    updated_at: float = 0.0
    status: str = "IN_PROGRESS"

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2)

    @classmethod
    def from_json(cls, data: str) -> "TransferJournalState":
        return cls(**json.loads(data))


class ChunkMap:
    def __init__(self, total_chunks: int, initial_chunks: Optional[Sequence[int]] = None) -> None:
        self.total_chunks = total_chunks
        self._received: set[int] = set(initial_chunks or [])

    def mark_received(self, chunk_index: int) -> None:
        if 0 <= chunk_index < self.total_chunks:
            self._received.add(chunk_index)

    def is_received(self, chunk_index: int) -> bool:
        return chunk_index in self._received

    @property
    def received_count(self) -> int:
        return len(self._received)

    @property
    def is_complete(self) -> bool:
        return len(self._received) == self.total_chunks

    @property
    def missing_chunks(self) -> list[int]:
        return [i for i in range(self.total_chunks) if i not in self._received]

    @property
    def received_chunks(self) -> list[int]:
        return sorted(list(self._received))

    def get_sparse_ranges(self) -> list[tuple[int, int]]:
        if not self._received:
            return []

        sorted_indices = sorted(self._received)
        ranges = []
        start = sorted_indices[0]
        end = start

        for idx in sorted_indices[1:]:
            if idx == end + 1:
                end = idx
            else:
                ranges.append((start, end))
                start = idx
                end = idx
        ranges.append((start, end))
        return ranges

    def populate_from_ranges(self, ranges: Sequence[tuple[int, int]]) -> None:
        for start, end in ranges:
            for i in range(start, end + 1):
                self.mark_received(i)


class TransferJournal:
    def __init__(self, state_dir: str | Path = ".nomtp-state") -> None:
        self.state_dir = Path(state_dir)
        self.state_dir.mkdir(parents=True, exist_ok=True)

    def _get_path(self, transfer_id: str | uuid.UUID) -> Path:
        return self.state_dir / f"{transfer_id}.json"

    def save(self, state: TransferJournalState) -> None:
        path = self._get_path(state.transfer_id)
        temp_path = path.with_suffix(".tmp")
        temp_path.write_text(state.to_json(), encoding="utf-8")
        temp_path.replace(path)

    def load(self, transfer_id: str | uuid.UUID) -> Optional[TransferJournalState]:
        path = self._get_path(transfer_id)
        if not path.exists():
            return None
        try:
            return TransferJournalState.from_json(path.read_text(encoding="utf-8"))
        except Exception:
            return None

    def delete(self, transfer_id: str | uuid.UUID) -> None:
        path = self._get_path(transfer_id)
        if path.exists():
            path.unlink(missing_ok=True)

    def list_all(self) -> list[TransferJournalState]:
        states = []
        for file in self.state_dir.glob("*.json"):
            try:
                state = TransferJournalState.from_json(file.read_text(encoding="utf-8"))
                states.append(state)
            except Exception:
                continue
        return states
