---
layout: home

hero:
  name: "NOMTP"
  text: "Network-Oriented Media Transfer Protocol"
  tagline: "A purpose-built, high-throughput binary protocol for file, media, object, and streaming data transfer."
  actions:
    - theme: brand
      text: Get Started
      link: /getting-started
    - theme: alt
      text: Protocol Specification
      link: /protocol
    - theme: alt
      text: GitHub
      link: https://github.com/TypeAbdullah/nomtp

features:
  - icon: ⚡
    title: High-Throughput Framing
    details: Compact 38-byte fixed binary header with zero JSON overhead, CRC16 header verification, and Big-Endian byte order.
  - icon: ↻
    title: Native Resumability
    details: Bitmap-driven chunk maps and persistent state journals allow instant recovery from network disconnects without restarting.
  - icon: 🛡️
    title: Hierarchical Integrity
    details: Multi-level Merkle tree hashing (CRC32C chunk checksums + SHA-256 root) for rapid per-chunk and whole-file validation.
  - icon: 🔀
    title: Parallel Multiplexing
    details: Concurrent chunk streams across single or pooled connections with priority scheduling and window flow control.
  - icon: 📦
    title: Content Addressing & Dedup
    details: Cryptographic content digests detect duplicate files pre-transfer, eliminating redundant network payloads.
  - icon: ☁️
    title: Pluggable Storage Backends
    details: First-class abstractions for Local Filesystem (with atomic staging), In-Memory, and AWS S3 / Cloudflare R2 object stores.
---

<div style="margin-top: 3rem; text-align: center;">
  <span class="hero-badge">⚡ NOMTP Reference Implementation v0.1.0 (Python 3.12+)</span>
</div>

## Quick Start

::: code-group

```python [Python Async API]
import asyncio
from nomtp import Client

async def main():
    async with Client(host="localhost", port=9000, auth_token="secret_key") as client:
        result = await client.upload(
            local_path="movie.mkv",
            remote_path="media/movie.mkv",
            parallel=4,
            resume=True
        )
        print(f"Uploaded {result.bytes_transferred:,} bytes in {result.duration_sec:.2f}s")

if __name__ == "__main__":
    asyncio.run(main())
```

```bash [CLI]
# Start NOMTP Server
nomtp server ./storage --port 9000 --token secret_key

# Upload with 4 parallel chunk streams
nomtp upload movie.mkv --host localhost --port 9000 --token secret_key --parallel 4

# Run performance benchmark
nomtp benchmark --size-mb 50 --parallel 4
```

:::

---

## Why NOMTP over generic HTTP?

| Capability | Generic HTTP / REST | NOMTP Protocol |
| :--- | :--- | :--- |
| **Framing Overhead** | Verbose ASCII/JSON Headers | **Fixed 38-byte Binary Header** |
| **Resumability** | Ad-hoc byte range headers | **Native Chunk Bitmaps & Sparse Ranges** |
| **Integrity Verification** | End-of-file single hash | **Hierarchical Merkle Tree (Per-Chunk CRC32C)** |
| **Parallel Streams** | Separate HTTP requests / connections | **Multiplexed Logical Streams on Single Socket** |
| **Content Deduplication** | Application-specific logic | **Native Content-Addressed Pre-Transfer Checks** |
| **Storage Safety** | Partial files exposed on abort | **Quarantined Staging & Atomic Commit** |
