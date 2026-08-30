import gzip
import os
from enum import Enum
from typing import Optional

try:
    import zstandard as zstd
    HAS_ZSTD = True
except ImportError:
    HAS_ZSTD = False

from nomtp.frames import FrameFlags

NON_COMPRESSIBLE_EXTENSIONS = {
    ".zip", ".gz", ".bz2", ".xz", ".7z", ".tar.gz", ".tgz",
    ".jpg", ".jpeg", ".png", ".gif", ".webp", ".avif",
    ".mp4", ".mkv", ".mov", ".avi", ".webm", ".flv",
    ".mp3", ".aac", ".flac", ".ogg", ".wav",
    ".pdf", ".iso", ".dmg", ".pkg",
}


class CompressionAlgorithm(str, Enum):
    NONE = "none"
    ZSTD = "zstd"
    GZIP = "gzip"


def should_compress_path(path: str) -> bool:
    _, ext = os.path.splitext(path.lower())
    return ext not in NON_COMPRESSIBLE_EXTENSIONS


class Compressor:
    def __init__(self, algorithm: CompressionAlgorithm = CompressionAlgorithm.ZSTD, level: int = 3) -> None:
        self.algorithm = algorithm
        self.level = level
        self._zstd_cctx = None
        self._zstd_dctx = None

        if self.algorithm == CompressionAlgorithm.ZSTD and HAS_ZSTD:
            self._zstd_cctx = zstd.ZstdCompressor(level=self.level)
            self._zstd_dctx = zstd.ZstdDecompressor()
        elif self.algorithm == CompressionAlgorithm.ZSTD and not HAS_ZSTD:
            self.algorithm = CompressionAlgorithm.GZIP

    def compress(self, data: bytes) -> tuple[bytes, FrameFlags]:
        if not data or self.algorithm == CompressionAlgorithm.NONE:
            return data, FrameFlags.NONE

        if self.algorithm == CompressionAlgorithm.ZSTD and self._zstd_cctx:
            compressed = self._zstd_cctx.compress(data)
            if len(compressed) < len(data):
                return compressed, FrameFlags.COMPRESSED_ZSTD
            return data, FrameFlags.NONE

        if self.algorithm == CompressionAlgorithm.GZIP:
            compressed = gzip.compress(data, compresslevel=self.level)
            if len(compressed) < len(data):
                return compressed, FrameFlags.COMPRESSED_GZIP
            return data, FrameFlags.NONE

        return data, FrameFlags.NONE

    def decompress(self, data: bytes, flags: FrameFlags, uncompressed_size: Optional[int] = None) -> bytes:
        if flags & FrameFlags.COMPRESSED_ZSTD:
            if HAS_ZSTD and self._zstd_dctx:
                return self._zstd_dctx.decompress(data, max_output_size=uncompressed_size or 64 * 1024 * 1024)
            raise RuntimeError("Zstandard decompression requested but zstandard module not available")

        if flags & FrameFlags.COMPRESSED_GZIP:
            return gzip.decompress(data)

        return data
