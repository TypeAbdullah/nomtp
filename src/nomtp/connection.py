import asyncio
import ssl
import time
import uuid
from typing import Any, Callable, Optional

from nomtp.codec import StreamDecoder
from nomtp.errors import ErrorCode, NOMTPError, ProtocolError
from nomtp.frames import (
    Frame,
    FrameFlags,
    FrameHeader,
    FrameType,
    NOMTP_MAGIC,
    NOMTP_VERSION_1,
)
from nomtp.streams import Stream, StreamManager, StreamPriority


class Connection:
    def __init__(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
        is_server: bool = False,
        keepalive_interval: float = 30.0,
        keepalive_timeout: float = 15.0,
    ) -> None:
        self.reader = reader
        self.writer = writer
        self.is_server = is_server
        self.keepalive_interval = keepalive_interval
        self.keepalive_timeout = keepalive_timeout
        self.decoder = StreamDecoder()
        self.stream_manager = StreamManager()
        self.is_closed = False
        self._write_lock = asyncio.Lock()
        self._pending_requests: dict[int, asyncio.Future[Frame]] = {}
        self._next_request_id = 1
        self._frame_handler: Optional[Callable[[Frame], Any]] = None
        self._read_task: Optional[asyncio.Task[None]] = None
        self._keepalive_task: Optional[asyncio.Task[None]] = None
        self.last_activity = time.monotonic()

    def set_frame_handler(self, handler: Callable[[Frame], Any]) -> None:
        self._frame_handler = handler

    def start(self) -> None:
        self._read_task = asyncio.create_task(self._read_loop())
        if self.keepalive_interval > 0:
            self._keepalive_task = asyncio.create_task(self._keepalive_loop())

    async def _read_loop(self) -> None:
        try:
            while not self.is_closed:
                data = await self.reader.read(64 * 1024)
                if not data:
                    break
                self.last_activity = time.monotonic()
                self.decoder.feed(data)

                while True:
                    frame = self.decoder.next_frame()
                    if frame is None:
                        break
                    await self._dispatch_frame(frame)
        except Exception:
            pass
        finally:
            await self.close()

    async def _dispatch_frame(self, frame: Frame) -> None:
        if frame.header.frame_type == FrameType.PING:
            pong = Frame.create(
                frame_type=FrameType.PONG,
                stream_id=frame.header.stream_id,
                request_id=frame.header.request_id,
            )
            await self.send_frame(pong)
            return

        req_id = frame.header.request_id
        if req_id in self._pending_requests:
            fut = self._pending_requests.pop(req_id)
            if not fut.done():
                fut.set_result(frame)
            return

        stream_id = frame.header.stream_id
        if stream_id > 0:
            stream = self.stream_manager.get_stream(stream_id)
            if not stream:
                stream = self.stream_manager.get_or_create_remote_stream(stream_id)
            await stream.put_frame(frame)
            return

        if self._frame_handler:
            res = self._frame_handler(frame)
            if asyncio.iscoroutine(res):
                await res

    async def send_frame(self, frame: Frame) -> None:
        if self.is_closed:
            raise ProtocolError("Cannot send frame on closed connection")
        raw = frame.encode()
        async with self._write_lock:
            self.writer.write(raw)
            await self.writer.drain()
            self.last_activity = time.monotonic()

    async def request(self, frame: Frame, timeout: float = 30.0) -> Frame:
        if self.is_closed:
            raise ProtocolError("Cannot send request on closed connection")

        req_id = self._next_request_id
        self._next_request_id += 1
        frame.header.request_id = req_id

        loop = asyncio.get_running_loop()
        fut: asyncio.Future[Frame] = loop.create_future()
        self._pending_requests[req_id] = fut

        await self.send_frame(frame)
        try:
            return await asyncio.wait_for(fut, timeout=timeout)
        except asyncio.TimeoutError:
            self._pending_requests.pop(req_id, None)
            raise NOMTPError(f"Request timeout ({timeout}s)", code=ErrorCode.PROTOCOL_ERROR)

    async def _keepalive_loop(self) -> None:
        try:
            while not self.is_closed:
                await asyncio.sleep(self.keepalive_interval)
                now = time.monotonic()
                if now - self.last_activity >= self.keepalive_interval:
                    ping = Frame.create(frame_type=FrameType.PING)
                    try:
                        await self.request(ping, timeout=self.keepalive_timeout)
                    except Exception:
                        await self.close()
                        break
        except asyncio.CancelledError:
            pass

    async def close(self) -> None:
        if self.is_closed:
            return
        self.is_closed = True

        if self._keepalive_task and not self._keepalive_task.done():
            self._keepalive_task.cancel()

        for fut in self._pending_requests.values():
            if not fut.done():
                fut.set_exception(ProtocolError("Connection closed"))
        self._pending_requests.clear()
        self.stream_manager.close_all()

        try:
            self.writer.close()
            await self.writer.wait_closed()
        except Exception:
            pass
