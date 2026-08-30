import asyncio
import os
import ssl
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Optional

from nomtp.chunking import (
    DEFAULT_CHUNK_SIZE,
    calculate_adaptive_chunk_size,
    generate_chunk_descriptors,
)
from nomtp.codec import (
    AuthAckPayload,
    AuthPayload,
    ChunkAckPayload,
    ChunkDataPayload,
    ErrorPayload,
    HandshakeAckPayload,
    HandshakePayload,
    MetaOpPayload,
    MetaRespPayload,
    TransferAckPayload,
    TransferInitPayload,
)
from nomtp.compression import CompressionAlgorithm, Compressor, should_compress_path
from nomtp.config import ClientConfig
from nomtp.connection import Connection
from nomtp.errors import AuthenticationError, ErrorCode, IntegrityError, NOMTPError, ProtocolError
from nomtp.frames import Frame, FrameFlags, FrameType
from nomtp.integrity import IncrementalHasher, MerkleTree, compute_crc32c, compute_sha256
from nomtp.resume import ChunkMap, TransferJournal, TransferJournalState
from nomtp.security import create_client_ssl_context
from nomtp.streams import StreamPriority
from nomtp.transfer import TransferContext, TransferProgress, TransferState, TransferType


@dataclass
class TransferResult:
    transfer_id: uuid.UUID
    local_path: str
    remote_path: str
    total_size: int
    bytes_transferred: int
    duration_sec: float
    speed_bytes_sec: float
    dedup_hit: bool = False


class Client:
    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 9000,
        auth_token: Optional[str] = None,
        config: Optional[ClientConfig] = None,
    ) -> None:
        self.config = config or ClientConfig(host=host, port=port, auth_token=auth_token)
        self.journal = TransferJournal(self.config.state_dir)
        self.compressor = Compressor(algorithm=self.config.compression)
        self._connection: Optional[Connection] = None
        self._is_connected = False
        self._session_id: Optional[str] = None
        self._server_capabilities: list[str] = []

    async def __aenter__(self) -> "Client":
        await self.connect()
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        await self.close()

    async def connect(self) -> None:
        if self._is_connected and self._connection and not self._connection.is_closed:
            return

        ssl_ctx: Optional[ssl.SSLContext] = None
        if self.config.enable_tls:
            ssl_ctx = create_client_ssl_context(
                verify_cert=self.config.tls_verify,
                ca_cert_path=self.config.tls_ca_path,
            )

        reader, writer = await asyncio.open_connection(
            host=self.config.host,
            port=self.config.port,
            ssl=ssl_ctx,
        )

        self._connection = Connection(reader=reader, writer=writer, is_server=False)
        self._connection.start()
        self._is_connected = True

        await self._perform_handshake()
        if self.config.auth_token:
            await self._authenticate()

    async def _perform_handshake(self) -> None:
        if not self._connection:
            raise ProtocolError("Not connected")

        hs = HandshakePayload(
            client_version="1.0.0",
            capabilities=["resume", "compression", "parallel", "dedup", "merkle_hash"],
        )
        frame = Frame.create(frame_type=FrameType.HANDSHAKE, payload=hs.encode())
        resp = await self._connection.request(frame, timeout=self.config.timeout)

        if resp.header.frame_type != FrameType.HANDSHAKE_ACK:
            raise ProtocolError(f"Unexpected handshake response: {resp.header.frame_type}")

        ack = HandshakeAckPayload.decode(resp.payload)
        self._session_id = ack.session_id
        self._server_capabilities = ack.negotiated_capabilities

    async def _authenticate(self) -> None:
        if not self._connection:
            raise ProtocolError("Not connected")

        auth_p = AuthPayload(method="token", token=self.config.auth_token or "")
        frame = Frame.create(frame_type=FrameType.AUTH, payload=auth_p.encode())
        resp = await self._connection.request(frame, timeout=self.config.timeout)

        if resp.header.frame_type != FrameType.AUTH_ACK:
            raise AuthenticationError(f"Authentication failed: {resp.header.frame_type}")

        ack = AuthAckPayload.decode(resp.payload)
        if not ack.authenticated:
            raise AuthenticationError(ack.error_message or "Authentication rejected")

    async def close(self) -> None:
        if self._connection:
            await self._connection.close()
            self._connection = None
        self._is_connected = False

    async def upload(
        self,
        local_path: str | Path,
        remote_path: str,
        resume: bool = True,
        parallel: int = 4,
        chunk_size: Optional[int] = None,
        verify: bool = True,
        priority: StreamPriority = StreamPriority.NORMAL,
        progress_callback: Optional[Callable[[TransferProgress], None]] = None,
    ) -> TransferResult:
        await self.connect()
        assert self._connection is not None

        local_file = Path(local_path).resolve()
        if not local_file.exists():
            raise FileNotFoundError(f"Local file does not exist: {local_file}")

        total_size = local_file.stat().st_size
        effective_chunk_size = chunk_size or calculate_adaptive_chunk_size(
            total_size,
            min_chunk_size=self.config.min_chunk_size,
            max_chunk_size=self.config.max_chunk_size,
        )

        content_hash = ""
        merkle_root = ""
        if verify and total_size > 0:
            content_hash = await asyncio.to_thread(self._compute_file_hash, local_file)

        transfer_id = uuid.uuid4()
        descriptors = generate_chunk_descriptors(total_size, effective_chunk_size)

        ctx = TransferContext(
            transfer_id=transfer_id,
            transfer_type=TransferType.UPLOAD,
            local_path=str(local_file),
            remote_path=remote_path,
            total_size=total_size,
            chunk_size=effective_chunk_size,
            descriptors=descriptors,
            content_hash=content_hash,
            progress_callback=progress_callback,
        )

        init_payload = TransferInitPayload(
            transfer_type="upload",
            remote_path=remote_path,
            total_size=total_size,
            chunk_size=effective_chunk_size,
            total_chunks=len(descriptors),
            content_hash=content_hash,
            merkle_root=merkle_root,
        )
        init_frame = Frame.create(
            frame_type=FrameType.TRANSFER_INIT,
            payload=init_payload.encode(),
            transfer_id=transfer_id,
        )
        resp = await self._connection.request(init_frame, timeout=self.config.timeout)

        if resp.header.frame_type == FrameType.ERROR:
            err = ErrorPayload.decode(resp.payload)
            raise NOMTPError(err.message, code=err.code)

        ack = TransferAckPayload.decode(resp.payload)
        if not ack.accepted:
            raise NOMTPError(ack.error_message or "Upload rejected by server")

        if ack.dedup_hit:
            ctx.update_state(TransferState.COMPLETED)
            return TransferResult(
                transfer_id=transfer_id,
                local_path=str(local_file),
                remote_path=remote_path,
                total_size=total_size,
                bytes_transferred=0,
                duration_sec=0.001,
                speed_bytes_sec=0.0,
                dedup_hit=True,
            )

        ctx.update_state(TransferState.TRANSFERRING)
        start_time = time.time()

        existing_set = set(ack.existing_chunks)
        chunks_to_send = [d for d in descriptors if d.index not in existing_set]

        semaphore = asyncio.Semaphore(parallel)
        can_compress = should_compress_path(str(local_file))

        async def send_single_chunk(desc: Any) -> None:
            async with semaphore:
                chunk_bytes = await asyncio.to_thread(self._read_chunk_from_file, local_file, desc.offset, desc.length)
                crc = compute_crc32c(chunk_bytes)

                if can_compress:
                    payload_bytes, flags = self.compressor.compress(chunk_bytes)
                else:
                    payload_bytes, flags = chunk_bytes, FrameFlags.NONE

                chunk_payload = ChunkDataPayload(
                    chunk_index=desc.index,
                    offset=desc.offset,
                    uncompressed_length=len(chunk_bytes),
                    checksum_crc32c=crc,
                    data=payload_bytes,
                )
                chunk_frame = Frame.create(
                    frame_type=FrameType.CHUNK_DATA,
                    payload=chunk_payload.encode(),
                    transfer_id=transfer_id,
                    flags=flags,
                )
                chunk_resp = await self._connection.request(chunk_frame, timeout=self.config.timeout)

                if chunk_resp.header.frame_type == FrameType.ERROR:
                    err = ErrorPayload.decode(chunk_resp.payload)
                    raise NOMTPError(err.message, code=err.code)

                ctx.mark_chunk_done(desc.index, len(chunk_bytes))

        await asyncio.gather(*(send_single_chunk(d) for d in chunks_to_send))

        complete_frame = Frame.create(
            frame_type=FrameType.TRANSFER_COMPLETE,
            transfer_id=transfer_id,
        )
        comp_resp = await self._connection.request(complete_frame, timeout=self.config.timeout)

        ctx.update_state(TransferState.COMPLETED)
        duration = max(0.001, time.time() - start_time)

        return TransferResult(
            transfer_id=transfer_id,
            local_path=str(local_file),
            remote_path=remote_path,
            total_size=total_size,
            bytes_transferred=total_size,
            duration_sec=duration,
            speed_bytes_sec=total_size / duration,
        )

    async def download(
        self,
        remote_path: str,
        local_path: str | Path,
        resume: bool = True,
        parallel: int = 4,
        verify: bool = True,
        progress_callback: Optional[Callable[[TransferProgress], None]] = None,
    ) -> TransferResult:
        await self.connect()
        stat_res = await self.stat(remote_path)
        if not stat_res.get("exists", False):
            raise NOMTPError(f"Remote file does not exist: {remote_path}", code=ErrorCode.FILE_NOT_FOUND)

        total_size = stat_res.get("size", 0)
        local_target = Path(local_path).resolve()
        local_target.parent.mkdir(parents=True, exist_ok=True)

        transfer_id = uuid.uuid4()
        chunk_size = self.config.chunk_size
        descriptors = generate_chunk_descriptors(total_size, chunk_size)

        ctx = TransferContext(
            transfer_id=transfer_id,
            transfer_type=TransferType.DOWNLOAD,
            local_path=str(local_target),
            remote_path=remote_path,
            total_size=total_size,
            chunk_size=chunk_size,
            descriptors=descriptors,
            progress_callback=progress_callback,
        )

        staging_target = local_target.with_suffix(".nomtp.part")
        with open(staging_target, "a+b") as f:
            f.truncate(total_size)

        ctx.update_state(TransferState.TRANSFERRING)
        start_time = time.time()

        semaphore = asyncio.Semaphore(parallel)

        async def fetch_chunk(desc: Any) -> None:
            async with semaphore:
                payload = MetaOpPayload(
                    operation="read_chunk",
                    path=remote_path,
                    extra={"offset": desc.offset, "length": desc.length},
                )
                frame = Frame.create(frame_type=FrameType.META_OP, payload=payload.encode())
                resp = await self._connection.request(frame, timeout=self.config.timeout)
                resp_p = MetaRespPayload.decode(resp.payload)
                if not resp_p.success:
                    raise NOMTPError(f"Failed to read chunk: {resp_p.error_message}")
                raw_bytes = bytes.fromhex(resp_p.result["data_hex"])
                await asyncio.to_thread(self._write_chunk_to_file, staging_target, desc.offset, raw_bytes)
                ctx.mark_chunk_done(desc.index, len(raw_bytes))

        if descriptors:
            await asyncio.gather(*(fetch_chunk(d) for d in descriptors))

        staging_target.replace(local_target)
        ctx.update_state(TransferState.COMPLETED)
        duration = max(0.001, time.time() - start_time)

        return TransferResult(
            transfer_id=transfer_id,
            local_path=str(local_target),
            remote_path=remote_path,
            total_size=total_size,
            bytes_transferred=total_size,
            duration_sec=duration,
            speed_bytes_sec=total_size / duration if duration > 0 else 0,
        )

    def _write_chunk_to_file(self, path: Path, offset: int, data: bytes) -> None:
        with open(path, "r+b" if path.exists() else "w+b") as f:
            f.seek(offset)
            f.write(data)

    async def stat(self, remote_path: str) -> dict[str, Any]:
        await self.connect()
        assert self._connection is not None
        payload = MetaOpPayload(operation="stat", path=remote_path)
        frame = Frame.create(frame_type=FrameType.META_OP, payload=payload.encode())
        resp = await self._connection.request(frame, timeout=self.config.timeout)
        resp_p = MetaRespPayload.decode(resp.payload)
        return resp_p.result

    async def list(self, remote_path: str = "") -> list[dict[str, Any]]:
        await self.connect()
        assert self._connection is not None
        payload = MetaOpPayload(operation="list", path=remote_path)
        frame = Frame.create(frame_type=FrameType.META_OP, payload=payload.encode())
        resp = await self._connection.request(frame, timeout=self.config.timeout)
        resp_p = MetaRespPayload.decode(resp.payload)
        return resp_p.result.get("items", [])

    async def delete(self, remote_path: str) -> bool:
        await self.connect()
        assert self._connection is not None
        payload = MetaOpPayload(operation="delete", path=remote_path)
        frame = Frame.create(frame_type=FrameType.META_OP, payload=payload.encode())
        resp = await self._connection.request(frame, timeout=self.config.timeout)
        resp_p = MetaRespPayload.decode(resp.payload)
        return resp_p.success

    def _read_chunk_from_file(self, path: Path, offset: int, length: int) -> bytes:
        with open(path, "rb") as f:
            f.seek(offset)
            return f.read(length)

    def _compute_file_hash(self, path: Path) -> str:
        hasher = IncrementalHasher("sha256")
        with open(path, "rb") as f:
            while chunk := f.read(1024 * 1024):
                hasher.update(chunk)
        return hasher.hexdigest()
