import json
import struct
import uuid
import zlib
from dataclasses import asdict, dataclass, field
from typing import Any, Optional, Tuple

from nomtp.errors import ErrorCode, FrameDecodeError, ProtocolError
from nomtp.frames import (
    HEADER_SIZE,
    MAX_PAYLOAD_SIZE,
    Frame,
    FrameFlags,
    FrameHeader,
    FrameType,
)


@dataclass(slots=True)
class HandshakePayload:
    client_version: str
    capabilities: list[str]
    max_frame_size: int = MAX_PAYLOAD_SIZE
    max_concurrent_streams: int = 16
    auth_methods: list[str] = field(default_factory=lambda: ["token", "mtls", "none"])

    def encode(self) -> bytes:
        data = {
            "client_version": self.client_version,
            "capabilities": self.capabilities,
            "max_frame_size": self.max_frame_size,
            "max_concurrent_streams": self.max_concurrent_streams,
            "auth_methods": self.auth_methods,
        }
        return json.dumps(data).encode("utf-8")

    @classmethod
    def decode(cls, data: bytes) -> "HandshakePayload":
        obj = json.loads(data.decode("utf-8"))
        return cls(
            client_version=obj["client_version"],
            capabilities=obj.get("capabilities", []),
            max_frame_size=obj.get("max_frame_size", MAX_PAYLOAD_SIZE),
            max_concurrent_streams=obj.get("max_concurrent_streams", 16),
            auth_methods=obj.get("auth_methods", []),
        )


@dataclass(slots=True)
class HandshakeAckPayload:
    server_version: str
    negotiated_capabilities: list[str]
    max_frame_size: int
    max_concurrent_streams: int
    selected_auth: str
    session_id: str

    def encode(self) -> bytes:
        data = {
            "server_version": self.server_version,
            "negotiated_capabilities": self.negotiated_capabilities,
            "max_frame_size": self.max_frame_size,
            "max_concurrent_streams": self.max_concurrent_streams,
            "selected_auth": self.selected_auth,
            "session_id": self.session_id,
        }
        return json.dumps(data).encode("utf-8")

    @classmethod
    def decode(cls, data: bytes) -> "HandshakeAckPayload":
        obj = json.loads(data.decode("utf-8"))
        return cls(
            server_version=obj["server_version"],
            negotiated_capabilities=obj.get("negotiated_capabilities", []),
            max_frame_size=obj["max_frame_size"],
            max_concurrent_streams=obj["max_concurrent_streams"],
            selected_auth=obj["selected_auth"],
            session_id=obj["session_id"],
        )


@dataclass(slots=True)
class AuthPayload:
    method: str
    token: str = ""
    client_id: str = ""
    extra: dict[str, Any] = field(default_factory=dict)

    def encode(self) -> bytes:
        return json.dumps(asdict(self)).encode("utf-8")

    @classmethod
    def decode(cls, data: bytes) -> "AuthPayload":
        obj = json.loads(data.decode("utf-8"))
        return cls(
            method=obj["method"],
            token=obj.get("token", ""),
            client_id=obj.get("client_id", ""),
            extra=obj.get("extra", {}),
        )


@dataclass(slots=True)
class AuthAckPayload:
    authenticated: bool
    client_id: str
    permissions: list[str]
    expires_at: Optional[float] = None
    error_message: Optional[str] = None

    def encode(self) -> bytes:
        return json.dumps(asdict(self)).encode("utf-8")

    @classmethod
    def decode(cls, data: bytes) -> "AuthAckPayload":
        obj = json.loads(data.decode("utf-8"))
        return cls(
            authenticated=obj["authenticated"],
            client_id=obj["client_id"],
            permissions=obj.get("permissions", []),
            expires_at=obj.get("expires_at"),
            error_message=obj.get("error_message"),
        )


@dataclass(slots=True)
class TransferInitPayload:
    transfer_type: str
    remote_path: str
    total_size: int
    chunk_size: int
    total_chunks: int
    content_hash: str = ""
    merkle_root: str = ""
    mime_type: str = "application/octet-stream"
    metadata: dict[str, Any] = field(default_factory=dict)
    priority: int = 2

    def encode(self) -> bytes:
        return json.dumps(asdict(self)).encode("utf-8")

    @classmethod
    def decode(cls, data: bytes) -> "TransferInitPayload":
        obj = json.loads(data.decode("utf-8"))
        return cls(
            transfer_type=obj["transfer_type"],
            remote_path=obj["remote_path"],
            total_size=obj["total_size"],
            chunk_size=obj["chunk_size"],
            total_chunks=obj["total_chunks"],
            content_hash=obj.get("content_hash", ""),
            merkle_root=obj.get("merkle_root", ""),
            mime_type=obj.get("mime_type", "application/octet-stream"),
            metadata=obj.get("metadata", {}),
            priority=obj.get("priority", 2),
        )


@dataclass(slots=True)
class TransferAckPayload:
    accepted: bool
    transfer_id: str
    chunk_size: int
    existing_chunks: list[int] = field(default_factory=list)
    dedup_hit: bool = False
    error_message: Optional[str] = None

    def encode(self) -> bytes:
        return json.dumps(asdict(self)).encode("utf-8")

    @classmethod
    def decode(cls, data: bytes) -> "TransferAckPayload":
        obj = json.loads(data.decode("utf-8"))
        return cls(
            accepted=obj["accepted"],
            transfer_id=obj["transfer_id"],
            chunk_size=obj["chunk_size"],
            existing_chunks=obj.get("existing_chunks", []),
            dedup_hit=obj.get("dedup_hit", False),
            error_message=obj.get("error_message"),
        )


@dataclass(slots=True)
class ChunkDataPayload:
    chunk_index: int
    offset: int
    uncompressed_length: int
    checksum_crc32c: int
    data: bytes

    def encode(self) -> bytes:
        prefix = struct.pack("!QQII", self.chunk_index, self.offset, self.uncompressed_length, self.checksum_crc32c)
        return prefix + self.data

    @classmethod
    def decode(cls, payload: bytes) -> "ChunkDataPayload":
        if len(payload) < 24:
            raise FrameDecodeError(f"Chunk payload too short: {len(payload)} < 24 bytes")
        chunk_idx, offset, uncompressed_len, crc = struct.unpack("!QQII", payload[:24])
        data = payload[24:]
        return cls(
            chunk_index=chunk_idx,
            offset=offset,
            uncompressed_length=uncompressed_len,
            checksum_crc32c=crc,
            data=data,
        )


@dataclass(slots=True)
class ChunkAckPayload:
    chunk_index: int
    checksum_crc32c: int
    accepted: bool

    def encode(self) -> bytes:
        return struct.pack("!QIB", self.chunk_index, self.checksum_crc32c, 1 if self.accepted else 0)

    @classmethod
    def decode(cls, payload: bytes) -> "ChunkAckPayload":
        if len(payload) < 13:
            raise FrameDecodeError(f"ChunkAck payload too short: {len(payload)} < 13 bytes")
        chunk_idx, crc, accepted_byte = struct.unpack("!QIB", payload[:13])
        return cls(
            chunk_index=chunk_idx,
            checksum_crc32c=crc,
            accepted=bool(accepted_byte),
        )


@dataclass(slots=True)
class ErrorPayload:
    code: ErrorCode
    message: str
    details: dict[str, Any] = field(default_factory=dict)

    def encode(self) -> bytes:
        data = {
            "code": int(self.code),
            "code_name": self.code.name,
            "message": self.message,
            "details": self.details,
        }
        return json.dumps(data).encode("utf-8")

    @classmethod
    def decode(cls, data: bytes) -> "ErrorPayload":
        try:
            obj = json.loads(data.decode("utf-8"))
            try:
                code = ErrorCode(obj.get("code", ErrorCode.INTERNAL_ERROR))
            except ValueError:
                code = ErrorCode.INTERNAL_ERROR
            return cls(
                code=code,
                message=obj.get("message", "Unknown error"),
                details=obj.get("details", {}),
            )
        except Exception as e:
            return cls(
                code=ErrorCode.INVALID_FRAME,
                message=f"Corrupt error payload: {e}",
            )


@dataclass(slots=True)
class MetaOpPayload:
    operation: str
    path: str
    target_path: Optional[str] = None
    extra: dict[str, Any] = field(default_factory=dict)

    def encode(self) -> bytes:
        return json.dumps(asdict(self)).encode("utf-8")

    @classmethod
    def decode(cls, data: bytes) -> "MetaOpPayload":
        obj = json.loads(data.decode("utf-8"))
        return cls(
            operation=obj["operation"],
            path=obj["path"],
            target_path=obj.get("target_path"),
            extra=obj.get("extra", {}),
        )


@dataclass(slots=True)
class MetaRespPayload:
    success: bool
    operation: str
    path: str
    result: dict[str, Any] = field(default_factory=dict)
    error_code: Optional[int] = None
    error_message: Optional[str] = None

    def encode(self) -> bytes:
        return json.dumps(asdict(self)).encode("utf-8")

    @classmethod
    def decode(cls, data: bytes) -> "MetaRespPayload":
        obj = json.loads(data.decode("utf-8"))
        return cls(
            success=obj["success"],
            operation=obj["operation"],
            path=obj["path"],
            result=obj.get("result", {}),
            error_code=obj.get("error_code"),
            error_message=obj.get("error_message"),
        )


class StreamDecoder:
    def __init__(self, max_payload_size: int = MAX_PAYLOAD_SIZE) -> None:
        self._buffer = bytearray()
        self._max_payload_size = max_payload_size

    def feed(self, data: bytes) -> None:
        self._buffer.extend(data)

    def next_frame(self) -> Optional[Frame]:
        if len(self._buffer) < HEADER_SIZE:
            return None

        try:
            header = FrameHeader.decode(self._buffer[:HEADER_SIZE])
        except ValueError as e:
            raise FrameDecodeError(f"Header decode failed: {e}") from e

        if header.payload_length > self._max_payload_size:
            raise FrameDecodeError(
                f"Payload length {header.payload_length} exceeds limit {self._max_payload_size}"
            )

        total_frame_size = HEADER_SIZE + header.payload_length
        if len(self._buffer) < total_frame_size:
            return None

        payload = bytes(self._buffer[HEADER_SIZE:total_frame_size])
        del self._buffer[:total_frame_size]
        return Frame(header=header, payload=payload)

    def clear(self) -> None:
        self._buffer.clear()
