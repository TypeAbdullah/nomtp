from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from nomtp.chunking import DEFAULT_CHUNK_SIZE, DEFAULT_MAX_CHUNK_SIZE, DEFAULT_MIN_CHUNK_SIZE
from nomtp.compression import CompressionAlgorithm


@dataclass
class ServerConfig:
    host: str = "0.0.0.0"
    port: int = 9000
    storage_path: Path = field(default_factory=lambda: Path("./storage"))
    auth_token: Optional[str] = None
    enable_tls: bool = False
    tls_cert_path: Optional[Path] = None
    tls_key_path: Optional[Path] = None
    max_connections: int = 1024
    max_transfers: int = 128
    global_rate_limit_mb_s: float = 0.0
    enable_dedup: bool = True
    state_dir: Path = field(default_factory=lambda: Path("./.nomtp-state"))


@dataclass
class ClientConfig:
    host: str = "127.0.0.1"
    port: int = 9000
    auth_token: Optional[str] = None
    enable_tls: bool = False
    tls_verify: bool = True
    tls_ca_path: Optional[Path] = None
    chunk_size: int = DEFAULT_CHUNK_SIZE
    min_chunk_size: int = DEFAULT_MIN_CHUNK_SIZE
    max_chunk_size: int = DEFAULT_MAX_CHUNK_SIZE
    parallel_streams: int = 4
    compression: CompressionAlgorithm = CompressionAlgorithm.ZSTD
    rate_limit_mb_s: float = 0.0
    timeout: float = 30.0
    state_dir: Path = field(default_factory=lambda: Path("./.nomtp-state"))
