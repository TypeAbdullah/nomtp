import asyncio
import os
import ssl
import time
import uuid
from pathlib import Path
from typing import Any, Optional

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
from nomtp.compression import CompressionAlgorithm, Compressor
from nomtp.config import ServerConfig
from nomtp.connection import Connection
from nomtp.errors import ErrorCode, NOMTPError
from nomtp.frames import Frame, FrameFlags, FrameType, NOMTP_VERSION_1
from nomtp.integrity import compute_crc32c, compute_sha256
from nomtp.resume import ChunkMap, TransferJournal, TransferJournalState
from nomtp.scheduler import PriorityTransferScheduler
from nomtp.security import (
    AuthIdentity,
    Authenticator,
    Permission,
    QuotaConfig,
    QuotaManager,
    create_server_ssl_context,
)
from nomtp.storage import FilesystemStorage, StorageBackend
from nomtp.transfer import TransferContext, TransferState, TransferType


class Server:
    def __init__(
        self,
        config: Optional[ServerConfig] = None,
        storage: Optional[StorageBackend] = None,
    ) -> None:
        self.config = config or ServerConfig()
        self.storage = storage or FilesystemStorage(self.config.storage_path)
        self.authenticator = Authenticator(default_token=self.config.auth_token)
        self.quota_manager = QuotaManager(
            QuotaConfig(
                max_active_connections=self.config.max_connections,
                max_active_transfers=self.config.max_transfers,
            )
        )
        self.scheduler = PriorityTransferScheduler(
            max_concurrent_transfers=self.config.max_transfers,
            global_rate_limit_bytes_sec=self.config.global_rate_limit_mb_s * 1024 * 1024,
        )
        self.journal = TransferJournal(self.config.state_dir)
        self.compressor = Compressor()

        self._active_connections: set[Connection] = set()
        self._active_transfers: dict[uuid.UUID, TransferContext] = {}
        self._content_hash_index: dict[str, str] = {}
        self._server: Optional[asyncio.Server] = None
        self._is_running = False
        self._shutdown_event = asyncio.Event()

    async def start(self) -> None:
        ssl_ctx: Optional[ssl.SSLContext] = None
        if self.config.enable_tls and self.config.tls_cert_path and self.config.tls_key_path:
            ssl_ctx = create_server_ssl_context(
                cert_path=self.config.tls_cert_path,
                key_path=self.config.tls_key_path,
            )

        self._server = await asyncio.start_server(
            self._handle_client,
            host=self.config.host,
            port=self.config.port,
            ssl=ssl_ctx,
        )
        self._is_running = True

    async def stop(self) -> None:
        self._is_running = False
        self._shutdown_event.set()

        if self._server:
            self._server.close()
            await self._server.wait_closed()

        for conn in list(self._active_connections):
            await conn.close()
        self._active_connections.clear()

    async def serve_forever(self) -> None:
        await self.start()
        await self._shutdown_event.wait()

    async def _handle_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            await self.quota_manager.acquire_connection()
        except NOMTPError:
            writer.close()
            await writer.wait_closed()
            return

        conn = Connection(reader=reader, writer=writer, is_server=True)
        self._active_connections.add(conn)

        authenticated_identity: Optional[AuthIdentity] = None
        if not self.authenticator.identities:
            authenticated_identity = AuthIdentity(client_id="anonymous", permissions=Permission.ALL)

        async def frame_handler(frame: Frame) -> None:
            nonlocal authenticated_identity
            try:
                await self._process_frame(conn, frame, authenticated_identity)
            except Exception as e:
                err_payload = ErrorPayload(
                    code=ErrorCode.INTERNAL_ERROR,
                    message=str(e),
                )
                err_frame = Frame.create(
                    frame_type=FrameType.ERROR,
                    payload=err_payload.encode(),
                    stream_id=frame.header.stream_id,
                    request_id=frame.header.request_id,
                    transfer_id=frame.header.transfer_id,
                )
                await conn.send_frame(err_frame)

        conn.set_frame_handler(frame_handler)
        conn.start()

        try:
            while not conn.is_closed and self._is_running:
                await asyncio.sleep(0.5)
        finally:
            self._active_connections.discard(conn)
            await self.quota_manager.release_connection()
            await conn.close()

    async def _process_frame(
        self,
        conn: Connection,
        frame: Frame,
        identity: Optional[AuthIdentity],
    ) -> None:
        ftype = frame.header.frame_type

        if ftype == FrameType.HANDSHAKE:
            hs = HandshakePayload.decode(frame.payload)
            ack = HandshakeAckPayload(
                server_version="1.0.0",
                negotiated_capabilities=["resume", "compression", "parallel", "dedup", "merkle_hash"],
                max_frame_size=64 * 1024 * 1024,
                max_concurrent_streams=128,
                selected_auth="token" if self.authenticator.identities else "none",
                session_id=str(uuid.uuid4()),
            )
            resp = Frame.create(
                frame_type=FrameType.HANDSHAKE_ACK,
                payload=ack.encode(),
                stream_id=frame.header.stream_id,
                request_id=frame.header.request_id,
            )
            await conn.send_frame(resp)
            return

        if ftype == FrameType.AUTH:
            auth_payload = AuthPayload.decode(frame.payload)
            try:
                ident = self.authenticator.authenticate_token(auth_payload.token)
                ack = AuthAckPayload(
                    authenticated=True,
                    client_id=ident.client_id,
                    permissions=ident.permissions.to_list(),
                )
            except Exception as e:
                ack = AuthAckPayload(
                    authenticated=False,
                    client_id="",
                    permissions=[],
                    error_message=str(e),
                )
            resp = Frame.create(
                frame_type=FrameType.AUTH_ACK,
                payload=ack.encode(),
                stream_id=frame.header.stream_id,
                request_id=frame.header.request_id,
            )
            await conn.send_frame(resp)
            return

        if ftype == FrameType.TRANSFER_INIT:
            init_payload = TransferInitPayload.decode(frame.payload)
            transfer_id = frame.header.transfer_id
            if transfer_id.int == 0:
                transfer_id = uuid.uuid4()

            if self.config.enable_dedup and init_payload.content_hash:
                if init_payload.content_hash in self._content_hash_index:
                    existing_path = self._content_hash_index[init_payload.content_hash]
                    if await self.storage.exists(existing_path):
                        if existing_path != init_payload.remote_path:
                            await self.storage.copy(existing_path, init_payload.remote_path)
                        ack = TransferAckPayload(
                            accepted=True,
                            transfer_id=str(transfer_id),
                            chunk_size=init_payload.chunk_size,
                            dedup_hit=True,
                        )
                        resp = Frame.create(
                            frame_type=FrameType.TRANSFER_ACK,
                            payload=ack.encode(),
                            stream_id=frame.header.stream_id,
                            request_id=frame.header.request_id,
                            transfer_id=transfer_id,
                            flags=FrameFlags.DEDUP_MATCH,
                        )
                        await conn.send_frame(resp)
                        return

            staging_path = f".staging_{transfer_id}"
            await self.storage.allocate_space(staging_path, init_payload.total_size)

            ctx = TransferContext(
                transfer_id=transfer_id,
                transfer_type=TransferType.UPLOAD if init_payload.transfer_type == "upload" else TransferType.DOWNLOAD,
                local_path="",
                remote_path=init_payload.remote_path,
                total_size=init_payload.total_size,
                chunk_size=init_payload.chunk_size,
                content_hash=init_payload.content_hash,
                merkle_root=init_payload.merkle_root,
                state=TransferState.TRANSFERRING,
            )
            self._active_transfers[transfer_id] = ctx

            ack = TransferAckPayload(
                accepted=True,
                transfer_id=str(transfer_id),
                chunk_size=init_payload.chunk_size,
                existing_chunks=[],
            )
            resp = Frame.create(
                frame_type=FrameType.TRANSFER_ACK,
                payload=ack.encode(),
                stream_id=frame.header.stream_id,
                request_id=frame.header.request_id,
                transfer_id=transfer_id,
            )
            await conn.send_frame(resp)
            return

        if ftype == FrameType.CHUNK_DATA:
            chunk = ChunkDataPayload.decode(frame.payload)
            transfer_id = frame.header.transfer_id
            ctx = self._active_transfers.get(transfer_id)

            if not ctx:
                err = Frame.create(
                    frame_type=FrameType.ERROR,
                    payload=ErrorPayload(code=ErrorCode.TRANSFER_NOT_FOUND, message="Transfer not found").encode(),
                    stream_id=frame.header.stream_id,
                    request_id=frame.header.request_id,
                    transfer_id=transfer_id,
                )
                await conn.send_frame(err)
                return

            decompressed = self.compressor.decompress(
                chunk.data,
                frame.header.flags,
                uncompressed_size=chunk.uncompressed_length,
            )

            crc = compute_crc32c(decompressed)
            if crc != chunk.checksum_crc32c:
                err = Frame.create(
                    frame_type=FrameType.ERROR,
                    payload=ErrorPayload(code=ErrorCode.CHUNK_CHECKSUM_MISMATCH, message="CRC mismatch").encode(),
                    stream_id=frame.header.stream_id,
                    request_id=frame.header.request_id,
                    transfer_id=transfer_id,
                )
                await conn.send_frame(err)
                return

            staging_path = f".staging_{transfer_id}"
            await self.storage.write_chunk(staging_path, chunk.offset, decompressed)
            ctx.mark_chunk_done(chunk.chunk_index, len(decompressed))

            ack = ChunkAckPayload(
                chunk_index=chunk.chunk_index,
                checksum_crc32c=crc,
                accepted=True,
            )
            resp = Frame.create(
                frame_type=FrameType.CHUNK_ACK,
                payload=ack.encode(),
                stream_id=frame.header.stream_id,
                request_id=frame.header.request_id,
                transfer_id=transfer_id,
            )
            await conn.send_frame(resp)
            return

        if ftype == FrameType.TRANSFER_COMPLETE:
            transfer_id = frame.header.transfer_id
            ctx = self._active_transfers.get(transfer_id)
            if ctx:
                staging_path = f".staging_{transfer_id}"
                await self.storage.commit_transfer(staging_path, ctx.remote_path)
                ctx.update_state(TransferState.COMPLETED)
                if ctx.content_hash:
                    self._content_hash_index[ctx.content_hash] = ctx.remote_path
                self._active_transfers.pop(transfer_id, None)

            resp = Frame.create(
                frame_type=FrameType.TRANSFER_STATUS_RESP,
                payload=b'{"status": "COMPLETED"}',
                stream_id=frame.header.stream_id,
                request_id=frame.header.request_id,
                transfer_id=transfer_id,
            )
            await conn.send_frame(resp)
            return

        if ftype == FrameType.RESUME_REQ:
            transfer_id = frame.header.transfer_id
            ctx = self._active_transfers.get(transfer_id)
            existing = ctx.chunk_map.received_chunks if ctx and ctx.chunk_map else []

            ack = TransferAckPayload(
                accepted=True,
                transfer_id=str(transfer_id),
                chunk_size=ctx.chunk_size if ctx else 1024 * 1024,
                existing_chunks=existing,
            )
            resp = Frame.create(
                frame_type=FrameType.RESUME_ACK,
                payload=ack.encode(),
                stream_id=frame.header.stream_id,
                request_id=frame.header.request_id,
                transfer_id=transfer_id,
            )
            await conn.send_frame(resp)
            return

        if ftype == FrameType.META_OP:
            meta = MetaOpPayload.decode(frame.payload)
            op = meta.operation.lower()

            if op == "stat":
                stat_res = await self.storage.stat(meta.path)
                result = {
                    "exists": stat_res is not None,
                    "size": stat_res.size if stat_res else 0,
                    "is_dir": stat_res.is_dir if stat_res else False,
                    "modified_at": stat_res.modified_at if stat_res else 0.0,
                }
                resp_payload = MetaRespPayload(success=stat_res is not None, operation="stat", path=meta.path, result=result)
            elif op == "list":
                items = await self.storage.list_dir(meta.path)
                result = {
                    "items": [
                        {"path": i.path, "size": i.size, "is_dir": i.is_dir, "modified_at": i.modified_at}
                        for i in items
                    ]
                }
                resp_payload = MetaRespPayload(success=True, operation="list", path=meta.path, result=result)
            elif op == "delete":
                deleted = await self.storage.delete(meta.path)
                resp_payload = MetaRespPayload(success=deleted, operation="delete", path=meta.path)
            elif op == "rename" and meta.target_path:
                renamed = await self.storage.rename(meta.path, meta.target_path)
                resp_payload = MetaRespPayload(success=renamed, operation="rename", path=meta.path)
            elif op == "read_chunk":
                offset = meta.extra.get("offset", 0)
                length = meta.extra.get("length", 1024 * 1024)
                chunk_data = await self.storage.read_chunk(meta.path, offset, length)
                result = {"data_hex": chunk_data.hex(), "length": len(chunk_data)}
                resp_payload = MetaRespPayload(success=True, operation="read_chunk", path=meta.path, result=result)
            else:
                resp_payload = MetaRespPayload(success=False, operation=op, path=meta.path, error_message=f"Unknown op {op}")

            resp = Frame.create(
                frame_type=FrameType.META_RESP,
                payload=resp_payload.encode(),
                stream_id=frame.header.stream_id,
                request_id=frame.header.request_id,
            )
            await conn.send_frame(resp)
            return
