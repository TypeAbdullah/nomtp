# NOMTP Architecture

NOMTP is layered cleanly to separate transport, multiplexing, state machines, and storage backends.

```text
┌────────────────────────────────────────────────────────┐
│             Application / Python API / CLI             │
├────────────────────────────────────────────────────────┤
│          Transfer Lifecycle & Resume Engine            │
│  (Chunk Maps, Merkle Trees, Deduplication, Scheduler)  │
├────────────────────────────────────────────────────────┤
│           Stream Multiplexer & Binary Codec            │
│       (38-Byte Framing, CRC16 Checksum, Zstandard)     │
├────────────────────────────────────────────────────────┤
│            Security & Authentication Layer             │
│          (TLS 1.3, Token Auth, Permissions)            │
├────────────────────────────────────────────────────────┤
│                    TCP / QUIC / IP                     │
└────────────────────────────────────────────────────────┘
```

---

## 1. Zero-Copy & Low-Copy I/O

NOMTP minimizes data copies by utilizing Python `memoryview` objects and direct slice references. Large files are never held in full in RAM:

```text
Disk -> Read Buffer -> Protocol Frame (with CRC32C) -> Socket
```

---

## 2. Transfer State Lifecycle

Every transfer transition is tracked and persists in the transfer journal:

```mermaid
stateDiagram-v2
    [*] --> CREATED
    CREATED --> INITIALIZING: Compute Checksums & Descriptors
    INITIALIZING --> TRANSFERRING: Handshake & Transfer Ack
    TRANSFERRING --> VERIFYING: All Chunks Sent
    VERIFYING --> COMPLETED: Merkle Tree Matches & Atomic Rename
    TRANSFERRING --> PAUSED: Network Dropped
    PAUSED --> RESUMING: Reconnect & Verify Chunk Map
    RESUMING --> TRANSFERRING: Transmit Missing Chunks Only
```

---

## 3. Pluggable Storage Layer

All disk I/O passes through the `StorageBackend` abstraction:
- `FilesystemStorage`: Local high-performance file management with staging files and atomic rename.
- `MemoryStorage`: Fast volatile memory backend for testing and edge caches.
- `ObjectStorageAdapter`: S3/R2 cloud storage abstraction for direct integration with object stores.
