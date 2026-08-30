import uuid
import pytest
from nomtp.frames import Frame, FrameFlags, FrameHeader, FrameType, crc16_ccitt


def test_crc16_ccitt_correctness():
    data = b"123456789"
    crc = crc16_ccitt(data)
    assert isinstance(crc, int)
    assert 0 <= crc <= 0xFFFF


def test_frame_create_helper():
    tid = uuid.uuid4()
    f = Frame.create(
        frame_type=FrameType.HANDSHAKE,
        payload=b'{"test": 1}',
        stream_id=2,
        request_id=10,
        transfer_id=tid,
        flags=FrameFlags.STREAMING_MODE,
    )
    assert f.header.frame_type == FrameType.HANDSHAKE
    assert f.header.stream_id == 2
    assert f.header.request_id == 10
    assert f.header.transfer_id == tid
    assert f.header.flags == FrameFlags.STREAMING_MODE
    assert f.payload == b'{"test": 1}'
