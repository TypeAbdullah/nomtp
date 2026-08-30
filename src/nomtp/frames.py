import struct
import uuid
import zlib
from dataclasses import dataclass, field
from enum import IntEnum, IntFlag
from typing import Optional

NOMTP_MAGIC = b"NOMP"
NOMTP_VERSION_1 = 0x01
HEADER_STRUCT_FORMAT = "!4sBBHII16sIH"
HEADER_SIZE = struct.calcsize(HEADER_STRUCT_FORMAT)
MAX_PAYLOAD_SIZE = 64 * 1024 * 1024


class FrameType(IntEnum):
    HANDSHAKE = 0x01
    HANDSHAKE_ACK = 0x02
    AUTH = 0x03
    AUTH_ACK = 0x04
    PING = 0x05
    PONG = 0x06
    TRANSFER_INIT = 0x10
    TRANSFER_ACK = 0x11
    CHUNK_DATA = 0x12
    CHUNK_ACK = 0x13
    TRANSFER_COMPLETE = 0x14
    TRANSFER_STATUS = 0x15
    TRANSFER_STATUS_RESP = 0x16
    TRANSFER_CANCEL = 0x17
    RESUME_REQ = 0x18
    RESUME_ACK = 0x19
    META_OP = 0x20
    META_RESP = 0x21
    BATCH_REQ = 0x22
    BATCH_RESP = 0x23
    ERROR = 0xFE
    GOAWAY = 0xFF


class FrameFlags(IntFlag):
    NONE = 0x0000
    COMPRESSED_ZSTD = 0x0001
    COMPRESSED_GZIP = 0x0002
    STREAMING_MODE = 0x0004
    END_OF_STREAM = 0x0008
    DEDUP_MATCH = 0x0010
    RESUME_CAPABLE = 0x0020
    PRIORITY_HIGH = 0x0040
    PRIORITY_CRITICAL = 0x0080


def crc16_ccitt(data: bytes) -> int:
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


@dataclass(slots=True)
class FrameHeader:
    magic: bytes = NOMTP_MAGIC
    version: int = NOMTP_VERSION_1
    frame_type: FrameType = FrameType.PING
    flags: FrameFlags = FrameFlags.NONE
    stream_id: int = 0
    request_id: int = 0
    transfer_id: uuid.UUID = field(default_factory=lambda: uuid.UUID(int=0))
    payload_length: int = 0
    header_crc: int = 0

    def encode(self) -> bytes:
        raw_before_crc = struct.pack(
            "!4sBBHII16sI",
            self.magic,
            self.version,
            int(self.frame_type),
            int(self.flags),
            self.stream_id,
            self.request_id,
            self.transfer_id.bytes,
            self.payload_length,
        )
        self.header_crc = crc16_ccitt(raw_before_crc)
        return raw_before_crc + struct.pack("!H", self.header_crc)

    @classmethod
    def decode(cls, data: bytes | memoryview) -> "FrameHeader":
        if len(data) < HEADER_SIZE:
            raise ValueError(f"Header data too short: {len(data)} < {HEADER_SIZE}")

        raw_bytes = bytes(data[:HEADER_SIZE])
        unpacked = struct.unpack(HEADER_STRUCT_FORMAT, raw_bytes)
        magic, version, frame_type_raw, flags_raw, stream_id, req_id, tf_bytes, payload_len, crc = unpacked

        if magic != NOMTP_MAGIC:
            raise ValueError(f"Invalid magic: {magic!r}")

        expected_crc = crc16_ccitt(raw_bytes[: HEADER_SIZE - 2])
        if crc != expected_crc:
            raise ValueError(f"Header CRC mismatch: computed {expected_crc:04x} != expected {crc:04x}")

        try:
            ftype = FrameType(frame_type_raw)
        except ValueError:
            ftype = FrameType.ERROR

        return cls(
            magic=magic,
            version=version,
            frame_type=ftype,
            flags=FrameFlags(flags_raw),
            stream_id=stream_id,
            request_id=req_id,
            transfer_id=uuid.UUID(bytes=tf_bytes),
            payload_length=payload_len,
            header_crc=crc,
        )


@dataclass(slots=True)
class Frame:
    header: FrameHeader
    payload: bytes = b""

    def encode(self) -> bytes:
        self.header.payload_length = len(self.payload)
        return self.header.encode() + self.payload

    @classmethod
    def create(
        cls,
        frame_type: FrameType,
        payload: bytes = b"",
        stream_id: int = 0,
        request_id: int = 0,
        transfer_id: Optional[uuid.UUID] = None,
        flags: FrameFlags = FrameFlags.NONE,
        version: int = NOMTP_VERSION_1,
    ) -> "Frame":
        header = FrameHeader(
            magic=NOMTP_MAGIC,
            version=version,
            frame_type=frame_type,
            flags=flags,
            stream_id=stream_id,
            request_id=request_id,
            transfer_id=transfer_id or uuid.UUID(int=0),
            payload_length=len(payload),
        )
        return cls(header=header, payload=payload)
