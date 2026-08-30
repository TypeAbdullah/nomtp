from enum import IntEnum
from typing import Any, Optional


class ErrorCode(IntEnum):
    OK = 0x00
    PROTOCOL_ERROR = 0x01
    INVALID_FRAME = 0x02
    INVALID_REQUEST = 0x03
    VERSION_UNSUPPORTED = 0x04
    FRAME_TOO_LARGE = 0x05
    INTERNAL_ERROR = 0x06
    SERVER_BUSY = 0x07
    RESOURCE_LIMIT = 0x08
    NOT_IMPLEMENTED = 0x09

    AUTH_FAILED = 0x10
    UNAUTHORIZED = 0x11
    AUTH_EXPIRED = 0x12
    PERMISSION_DENIED = 0x13
    RATE_LIMITED = 0x14
    QUOTA_EXCEEDED = 0x15
    SESSION_NOT_FOUND = 0x16

    TRANSFER_NOT_FOUND = 0x20
    TRANSFER_EXPIRED = 0x21
    TRANSFER_ALREADY_EXISTS = 0x22
    TRANSFER_STATE_INVALID = 0x23
    CHUNK_OUT_OF_BOUNDS = 0x24
    CHUNK_CHECKSUM_MISMATCH = 0x25
    INTEGRITY_MISMATCH = 0x26
    TRANSFER_CANCELLED = 0x27

    STORAGE_ERROR = 0x30
    FILE_NOT_FOUND = 0x31
    FILE_EXISTS = 0x32
    INVALID_PATH = 0x33
    DISK_FULL = 0x34
    READ_ERROR = 0x35
    WRITE_ERROR = 0x36


class NOMTPError(Exception):
    def __init__(
        self,
        message: str,
        code: ErrorCode = ErrorCode.INTERNAL_ERROR,
        details: Optional[dict[str, Any]] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details or {}

    def __str__(self) -> str:
        if self.details:
            return f"[{self.code.name}] {self.message} (details={self.details})"
        return f"[{self.code.name}] {self.message}"


class ProtocolError(NOMTPError):
    def __init__(self, message: str, code: ErrorCode = ErrorCode.PROTOCOL_ERROR) -> None:
        super().__init__(message, code=code)


class FrameDecodeError(ProtocolError):
    def __init__(self, message: str) -> None:
        super().__init__(message, code=ErrorCode.INVALID_FRAME)


class AuthenticationError(NOMTPError):
    def __init__(self, message: str, code: ErrorCode = ErrorCode.AUTH_FAILED) -> None:
        super().__init__(message, code=code)


class TransferError(NOMTPError):
    def __init__(self, message: str, code: ErrorCode = ErrorCode.TRANSFER_STATE_INVALID) -> None:
        super().__init__(message, code=code)


class IntegrityError(NOMTPError):
    def __init__(self, message: str) -> None:
        super().__init__(message, code=ErrorCode.INTEGRITY_MISMATCH)


class StorageError(NOMTPError):
    def __init__(self, message: str, code: ErrorCode = ErrorCode.STORAGE_ERROR) -> None:
        super().__init__(message, code=code)


class QuotaExceededError(NOMTPError):
    def __init__(self, message: str) -> None:
        super().__init__(message, code=ErrorCode.QUOTA_EXCEEDED)


class RateLimitExceededError(NOMTPError):
    def __init__(self, message: str) -> None:
        super().__init__(message, code=ErrorCode.RATE_LIMITED)
