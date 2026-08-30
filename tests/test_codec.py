import uuid
import pytest
from nomtp.codec import (
    AuthPayload,
    ChunkAckPayload,
    ChunkDataPayload,
    ErrorPayload,
    HandshakePayload,
    StreamDecoder,
    TransferInitPayload,
)
from nomtp.errors import ErrorCode, FrameDecodeError
from nomtp.frames import HEADER_SIZE, Frame, FrameFlags, FrameHeader, FrameType


def test_frame_header_encode_decode():
    transfer_id = uuid.uuid4()
    header = FrameHeader(
        frame_type=FrameType.CHUNK_DATA,
        flags=FrameFlags.COMPRESSED_ZSTD | FrameFlags.PRIORITY_HIGH,
        stream_id=5,
        request_id=42,
        transfer_id=transfer_id,
        payload_length=1024,
    )
    encoded = header.encode()
    assert len(encoded) == HEADER_SIZE
    assert len(encoded) == 38

    decoded = FrameHeader.decode(encoded)
    assert decoded.frame_type == FrameType.CHUNK_DATA
    assert decoded.flags == (FrameFlags.COMPRESSED_ZSTD | FrameFlags.PRIORITY_HIGH)
    assert decoded.stream_id == 5
    assert decoded.request_id == 42
    assert decoded.transfer_id == transfer_id
    assert decoded.payload_length == 1024


def test_stream_decoder_chunked_feed():
    decoder = StreamDecoder()
    frame = Frame.create(
        frame_type=FrameType.PING,
        payload=b"Hello NOMTP",
        stream_id=1,
        request_id=99,
    )
    raw = frame.encode()

    assert decoder.next_frame() is None

    # Feed byte by byte
    for i in range(len(raw) - 1):
        decoder.feed(bytes([raw[i]]))
        assert decoder.next_frame() is None

    decoder.feed(bytes([raw[-1]]))
    parsed = decoder.next_frame()
    assert parsed is not None
    assert parsed.header.frame_type == FrameType.PING
    assert parsed.payload == b"Hello NOMTP"
    assert parsed.header.request_id == 99


def test_invalid_crc_detection():
    header = FrameHeader(frame_type=FrameType.PING)
    encoded = bytearray(header.encode())
    encoded[34] ^= 0xFF

    with pytest.raises(ValueError, match="Header CRC mismatch"):
        FrameHeader.decode(encoded)
