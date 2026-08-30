# NOMTP/1 Wire Protocol Specification

**Specification Version**: 1.0.0  
**Transport**: TCP + TLS 1.3 / QUIC  
**Endianness**: Big Endian (Network Byte Order)  
**Standard Port**: 9000  

---

## 1. Overview

The **Network-Oriented Media Transfer Protocol (NOMTP)** is a high-throughput, multiplexed binary protocol designed specifically for moving files, media, and object blobs over reliable, secure network transports. Unlike generic HTTP APIs, NOMTP incorporates native resumability, chunk maps, sparse random-access ranges, hierarchical Merkle tree integrity, stream-level flow control, and deduplication into the base wire format.

---

## 2. Wire Header Structure

Every NOMTP frame begins with a fixed 40-byte binary header, aligned to 8-byte boundaries for fast zero-copy memory mapping:

```text
 0                   1                   2                   3
 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                       MAGIC (b"NOMP")                         |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|    VERSION    |  FRAME_TYPE   |             FLAGS             |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                           STREAM_ID                           |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                          REQUEST_ID                           |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                                                               |
+                                                               +
|                                                               |
+                   TRANSFER_ID (128-bit UUID)                  +
|                                                               |
+                                                               +
|                                                               |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|                        PAYLOAD_LENGTH                         |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
|          HEADER_CRC           |
+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+-+
```

### Field Definitions

| Field | Type | Size | Description |
| :--- | :--- | :--- | :--- |
| `MAGIC` | `char[4]` | 4 bytes | Protocol identifier. Fixed to ASCII `NOMP` (`0x4E4F4D50`). |
| `VERSION` | `uint8` | 1 byte | Protocol version (`0x01` for NOMTP/1). |
| `FRAME_TYPE` | `uint8` | 1 byte | Identifier for the frame payload type. |
| `FLAGS` | `uint16` | 2 bytes | Bitwise frame flags (compression, stream mode, dedup). |
| `STREAM_ID` | `uint32` | 4 bytes | Multiplexed logical stream identifier (`0` for control). |
| `REQUEST_ID` | `uint32` | 4 bytes | Correlation ID for matching request/response pairs. |
| `TRANSFER_ID` | `uint8[16]`| 16 bytes| Global 128-bit UUID for tracking transfer sessions across reconnects. |
| `PAYLOAD_LENGTH`| `uint32` | 4 bytes | Length in bytes of the following payload (0 to 67,108,864). |
| `HEADER_CRC` | `uint16` | 2 bytes | CRC-16-CCITT calculated over the first 38 bytes of the header. |

---

## 3. Frame Types

| ID | Name | Direction | Description |
| :--- | :--- | :--- | :--- |
| `0x01` | `HANDSHAKE` | C -> S | Negotiates version, caps, and authentication methods. |
| `0x02` | `HANDSHAKE_ACK` | S -> C | Confirms session ID and supported capabilities. |
| `0x03` | `AUTH` | C -> S | Transmits client credentials or authentication token. |
| `0x04` | `AUTH_ACK` | S -> C | Confirms client authentication and permissions. |
| `0x05` | `PING` | Dual | Keepalive heartbeat probe. |
| `0x06` | `PONG` | Dual | Heartbeat probe response. |
| `0x10` | `TRANSFER_INIT` | C -> S | Initializes a file or stream transfer. |
| `0x11` | `TRANSFER_ACK` | S -> C | Accepts transfer and returns existing chunk map (for resume). |
| `0x12` | `CHUNK_DATA` | Dual | Transmits a binary data chunk with offset and CRC32C. |
| `0x13` | `CHUNK_ACK` | Dual | Confirms verified chunk write on the receiver. |
| `0x14` | `TRANSFER_COMPLETE` | Dual | Signals end of chunks and initiates integrity verification. |
| `0x15` | `TRANSFER_STATUS` | Dual | Queries progress and missing chunk ranges for a transfer. |
| `0x16` | `TRANSFER_STATUS_RESP`| Dual | Returns status and bitmap of completed chunk indices. |
| `0x17` | `TRANSFER_CANCEL` | Dual | Aborts active transfer and cleans up staging files. |
| `0x18` | `RESUME_REQ` | C -> S | Requests resume of existing transfer ID. |
| `0x19` | `RESUME_ACK` | S -> C | Returns bitmap of already stored chunks. |
| `0x20` | `META_OP` | C -> S | Lightweight metadata command (stat, list, delete, rename). |
| `0x21` | `META_RESP` | S -> C | Response to metadata command. |
| `0xFE` | `ERROR` | Dual | Communicates protocol or application error code. |
| `0xFF` | `GOAWAY` | Dual | Initiates graceful connection shutdown. |

---

## 4. State Machines

### 4.1 Connection Lifecycle
```mermaid
stateDiagram-v2
    [*] --> DISCONNECTED
    DISCONNECTED --> CONNECTING: Socket Open
    CONNECTING --> HANDSHAKE: Send HANDSHAKE
    HANDSHAKE --> AUTHENTICATING: Received HANDSHAKE_ACK
    AUTHENTICATING --> ESTABLISHED: Received AUTH_ACK(success=true)
    AUTHENTICATING --> DISCONNECTED: Auth Failed
    ESTABLISHED --> CLOSING: Send GOAWAY
    CLOSING --> CLOSED: Sockets closed
    CLOSED --> [*]
```

### 4.2 Transfer Lifecycle
```mermaid
stateDiagram-v2
    [*] --> CREATED
    CREATED --> INITIALIZING: Build Chunk Map & Hashes
    INITIALIZING --> TRANSFERRING: Received TRANSFER_ACK
    TRANSFERRING --> VERIFYING: All Chunks Sent
    VERIFYING --> COMPLETED: Merkle Tree Verified & File Renamed
    TRANSFERRING --> PAUSED: Connection Lost
    PAUSED --> RESUMING: Reconnected & Sent RESUME_REQ
    RESUMING --> TRANSFERRING: Received RESUME_ACK (Missing Chunks)
    TRANSFERRING --> FAILED: Checksum Mismatch / Error
    TRANSFERRING --> CANCELLED: Explicit Cancel
```

---

## 5. Resumability & Chunk Map Design

Each transfer splits files into chunks ranging from 64 KB up to 8 MB. The chunk bitmap allows both client and server to track sparse ranges:

```text
Received: [0..100, 102..500, 700..800]
Missing:  [101, 501..699, 801..N]
```

During reconnection, the client transmits `RESUME_REQ` with `TRANSFER_ID`. The server returns `RESUME_ACK` with the list of missing chunk indices. Only missing chunks are transmitted, avoiding re-uploading already verified data.

---

## 6. Integrity & Merkle Trees

Each `CHUNK_DATA` frame carries a 32-bit CRC32C checksum in its payload header. At the transfer level, leaf hashes are aggregated into a binary Merkle Tree:

```text
                 Root SHA-256 Hash
                    /         \
              Node 0             Node 1
              /    \             /    \
          Chunk0  Chunk1     Chunk2  Chunk3
```

The receiver validates each chunk immediately upon receipt, and validates the top-level Merkle root before committing the file via atomic rename.
