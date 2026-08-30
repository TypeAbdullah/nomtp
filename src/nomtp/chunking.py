import math
from dataclasses import dataclass
from typing import Iterator

DEFAULT_MIN_CHUNK_SIZE = 64 * 1024
DEFAULT_MAX_CHUNK_SIZE = 8 * 1024 * 1024
DEFAULT_CHUNK_SIZE = 1024 * 1024


@dataclass(slots=True)
class ChunkDescriptor:
    index: int
    offset: int
    length: int


def calculate_adaptive_chunk_size(
    file_size: int,
    min_chunk_size: int = DEFAULT_MIN_CHUNK_SIZE,
    max_chunk_size: int = DEFAULT_MAX_CHUNK_SIZE,
    target_chunks: int = 128,
) -> int:
    if file_size <= 0:
        return min_chunk_size
    if file_size <= min_chunk_size * target_chunks:
        return min_chunk_size

    chunk_size = 1 << math.ceil(math.log2(file_size / target_chunks))
    return max(min_chunk_size, min(chunk_size, max_chunk_size))


def generate_chunk_descriptors(
    total_size: int,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
) -> list[ChunkDescriptor]:
    if total_size <= 0:
        return []

    descriptors = []
    num_chunks = math.ceil(total_size / chunk_size)
    for idx in range(num_chunks):
        offset = idx * chunk_size
        length = min(chunk_size, total_size - offset)
        descriptors.append(ChunkDescriptor(index=idx, offset=offset, length=length))
    return descriptors
