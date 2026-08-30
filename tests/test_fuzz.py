import os
import pytest
from nomtp.codec import StreamDecoder
from nomtp.errors import FrameDecodeError
from nomtp.frames import FrameHeader


def test_fuzz_stream_decoder_random_bytes():
    decoder = StreamDecoder()
    for _ in range(100):
        garbage = os.urandom(1024)
        try:
            decoder.feed(garbage)
            while True:
                frame = decoder.next_frame()
                if frame is None:
                    break
        except (FrameDecodeError, ValueError):
            decoder.clear()


def test_fuzz_header_parser_malformed():
    for _ in range(100):
        corrupt_data = bytearray(os.urandom(40))
        # Ensure it has the magic
        corrupt_data[:4] = b"NOMP"
        try:
            FrameHeader.decode(corrupt_data)
        except ValueError:
            pass
