import hashlib
import math
import zlib
from typing import Optional, Sequence


def compute_crc32c(data: bytes | memoryview) -> int:
    return zlib.crc32(data) & 0xFFFFFFFF


def compute_sha256(data: bytes | memoryview) -> str:
    h = hashlib.sha256()
    h.update(data)
    return h.hexdigest()


class IncrementalHasher:
    def __init__(self, algorithm: str = "sha256") -> None:
        self.algorithm = algorithm
        if algorithm == "sha256":
            self._hasher = hashlib.sha256()
        elif algorithm == "blake2b":
            self._hasher = hashlib.blake2b()
        else:
            self._hasher = hashlib.sha256()
        self._total_bytes = 0

    def update(self, chunk: bytes | memoryview) -> None:
        self._hasher.update(chunk)
        self._total_bytes += len(chunk)

    def digest(self) -> bytes:
        return self._hasher.digest()

    def hexdigest(self) -> str:
        return self._hasher.hexdigest()

    @property
    def total_bytes(self) -> int:
        return self._total_bytes


class MerkleTree:
    def __init__(self, leaf_hashes: Optional[Sequence[str]] = None) -> None:
        self.leaf_hashes: list[str] = list(leaf_hashes) if leaf_hashes else []
        self._tree: list[list[str]] = []
        if self.leaf_hashes:
            self._build_tree()

    def add_leaf(self, leaf_hash: str) -> None:
        self.leaf_hashes.append(leaf_hash)
        self._build_tree()

    def _build_tree(self) -> None:
        if not self.leaf_hashes:
            self._tree = []
            return

        current_level = list(self.leaf_hashes)
        self._tree = [current_level]

        while len(current_level) > 1:
            next_level = []
            for i in range(0, len(current_level), 2):
                left = current_level[i]
                right = current_level[i + 1] if i + 1 < len(current_level) else left
                combined = hashlib.sha256(f"{left}:{right}".encode("utf-8")).hexdigest()
                next_level.append(combined)
            self._tree.append(next_level)
            current_level = next_level

    @property
    def root(self) -> str:
        if not self._tree:
            return ""
        return self._tree[-1][0]

    def get_proof(self, index: int) -> list[tuple[str, str]]:
        if not self._tree or index < 0 or index >= len(self.leaf_hashes):
            return []

        proof = []
        curr_idx = index
        for level in self._tree[:-1]:
            is_right_child = (curr_idx % 2 == 1)
            sibling_idx = curr_idx - 1 if is_right_child else curr_idx + 1
            if sibling_idx < len(level):
                sibling_hash = level[sibling_idx]
            else:
                sibling_hash = level[curr_idx]
            direction = "left" if is_right_child else "right"
            proof.append((direction, sibling_hash))
            curr_idx //= 2
        return proof

    @staticmethod
    def verify_proof(leaf_hash: str, proof: list[tuple[str, str]], expected_root: str) -> bool:
        current_hash = leaf_hash
        for direction, sibling_hash in proof:
            if direction == "left":
                combined = f"{sibling_hash}:{current_hash}"
            else:
                combined = f"{current_hash}:{sibling_hash}"
            current_hash = hashlib.sha256(combined.encode("utf-8")).hexdigest()
        return current_hash == expected_root
