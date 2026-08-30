import asyncio
from dataclasses import dataclass, field
from enum import IntEnum
from typing import Optional

from nomtp.frames import Frame


class StreamPriority(IntEnum):
    CRITICAL = 0
    HIGH = 1
    NORMAL = 2
    LOW = 3
    BACKGROUND = 4


class StreamState(IntEnum):
    IDLE = 0
    OPEN = 1
    HALF_CLOSED_LOCAL = 2
    HALF_CLOSED_REMOTE = 3
    CLOSED = 4
    RESET = 5


@dataclass
class Stream:
    stream_id: int
    priority: StreamPriority = StreamPriority.NORMAL
    state: StreamState = StreamState.OPEN
    inbound_queue: asyncio.Queue[Frame] = field(default_factory=asyncio.Queue)
    outbound_window: int = 16 * 1024 * 1024
    inbound_window: int = 16 * 1024 * 1024
    bytes_sent: int = 0
    bytes_received: int = 0

    async def put_frame(self, frame: Frame) -> None:
        if self.state in (StreamState.CLOSED, StreamState.RESET):
            return
        await self.inbound_queue.put(frame)
        self.bytes_received += len(frame.payload)

    async def get_frame(self, timeout: Optional[float] = None) -> Optional[Frame]:
        if timeout is not None:
            try:
                return await asyncio.wait_for(self.inbound_queue.get(), timeout=timeout)
            except asyncio.TimeoutError:
                return None
        return await self.inbound_queue.get()

    def close(self) -> None:
        self.state = StreamState.CLOSED


class StreamManager:
    def __init__(self, max_streams: int = 256) -> None:
        self.max_streams = max_streams
        self._streams: dict[int, Stream] = {}
        self._next_stream_id = 1
        self._lock = asyncio.Lock()

    async def create_stream(self, priority: StreamPriority = StreamPriority.NORMAL) -> Stream:
        async with self._lock:
            if len(self._streams) >= self.max_streams:
                raise RuntimeError(f"Max concurrent streams reached: {self.max_streams}")
            stream_id = self._next_stream_id
            self._next_stream_id += 2
            stream = Stream(stream_id=stream_id, priority=priority)
            self._streams[stream_id] = stream
            return stream

    def get_or_create_remote_stream(self, stream_id: int, priority: StreamPriority = StreamPriority.NORMAL) -> Stream:
        if stream_id not in self._streams:
            self._streams[stream_id] = Stream(stream_id=stream_id, priority=priority)
        return self._streams[stream_id]

    def get_stream(self, stream_id: int) -> Optional[Stream]:
        return self._streams.get(stream_id)

    def close_stream(self, stream_id: int) -> None:
        stream = self._streams.pop(stream_id, None)
        if stream:
            stream.close()

    def close_all(self) -> None:
        for stream in self._streams.values():
            stream.close()
        self._streams.clear()

    @property
    def active_stream_count(self) -> int:
        return len(self._streams)
