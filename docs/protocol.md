# Wire Protocol Specification (NOMTP/1)

The complete specification is standardized in the repository's root [`PROTOCOL.md`](https://github.com/nomtp/nomtp/blob/main/PROTOCOL.md).

## Frame Layout

Every frame on the wire contains a fixed 38-byte binary header:

```text
Field             Offset   Size     Description
MAGIC             0        4 bytes  ASCII 'NOMP' (0x4E4F4D50)
VERSION           4        1 byte   0x01 (NOMTP/1)
FRAME_TYPE        5        1 byte   Frame type opcode
FLAGS             6        2 bytes  Flags bitfield
STREAM_ID         8        4 bytes  Logical stream ID
REQUEST_ID        12       4 bytes  Request correlation ID
TRANSFER_ID       16       16 bytes 128-bit UUID
PAYLOAD_LENGTH    32       4 bytes  Length of payload in bytes
HEADER_CRC        36       2 bytes  CRC16-CCITT of header bytes 0-35
```

## Frame Types

| Opcode | Name | Purpose |
|---|---|---|
| `0x01` | `HANDSHAKE` | Protocol version negotiation and capabilities exchange |
| `0x02` | `HANDSHAKE_ACK` | Server session acknowledgment |
| `0x03` | `AUTH` | Client credentials and tokens |
| `0x04` | `AUTH_ACK` | Authentication verification result |
| `0x05` | `PING` | Heartbeat keepalive probe |
| `0x06` | `PONG` | Heartbeat probe reply |
| `0x10` | `TRANSFER_INIT` | Transfer negotiation and chunk map request |
| `0x11` | `TRANSFER_ACK` | Transfer acceptance and existing chunk bitmap |
| `0x12` | `CHUNK_DATA` | Binary chunk payload with CRC32C checksum |
| `0x13` | `CHUNK_ACK` | Chunk reception verification |
| `0x14` | `TRANSFER_COMPLETE`| Signals transfer completion |
| `0x18` | `RESUME_REQ` | Reconnects transfer session |
| `0x19` | `RESUME_ACK` | Returns missing chunks for resume |
| `0x20` | `META_OP` | Metadata actions (stat, list, delete, rename) |
| `0x21` | `META_RESP` | Metadata response |
| `0xFE` | `ERROR` | Error notification |
| `0xFF` | `GOAWAY` | Graceful shutdown notice |
