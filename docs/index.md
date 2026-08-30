# NOMTP: Network-Oriented Media Transfer Protocol

<div align="center">
  <p><strong>A purpose-built, high-throughput binary protocol for file, media, object, and data transfer.</strong></p>
  <p>Official Website: <a href="https://nomtp.abdullah.dpdns.org">nomtp.abdullah.dpdns.org</a></p>
</div>

---

## What is NOMTP?

**NOMTP** (Network-Oriented Media Transfer Protocol) is an open-source, next-generation application-layer transfer protocol designed to overcome the structural inefficiencies of generic HTTP file transfer mechanisms.

By integrating **binary framing**, **sparse chunk state maps**, **hierarchical Merkle tree integrity**, and **connection multiplexing**, NOMTP ensures that multi-gigabyte or high-frequency transfers operate at physical network limits with native resumability.

---

## Core Pillars

<div class="grid cards" markdown>

-   :zap: **High-Throughput Binary Framing**
    ---
    Fixed 38-byte header with zero JSON overhead, CRC16 validation, and Big-Endian byte order.

-   :arrows_counterclockwise: **Native Resumability**
    ---
    Bitmap-driven chunk maps and persistent state journals allow instant recovery from network drops without re-uploading completed data.

-   :shield: **Hierarchical Integrity Trees**
    ---
    Merkle tree hashing combining CRC32C per chunk and SHA-256 root validation for corruption detection.

-   :twisted_rightwards_arrows: **Parallel Chunk Streams**
    ---
    Multiplexed concurrent streams across single or pooled connections with priority scheduling.

-   :package: **Content Addressing & Deduplication**
    ---
    Cryptographic content hashes detect duplicate files pre-transfer, saving bandwidth and storage.

-   :cloud: **Pluggable Storage Abstraction**
    ---
    First-class support for Local Filesystems, In-Memory buffers, AWS S3, Cloudflare R2, and MinIO.

</div>

---

## Quick Example

=== "Python API"

    ```python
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
            print(f"Transfer complete: {result.bytes_transferred:,} bytes in {result.duration_sec:.2f}s")

    if __name__ == "__main__":
        asyncio.run(main())
    ```

=== "CLI"

    ```bash
    # Start server
    nomtp server ./storage --port 9000 --token secret_key

    # Upload file with 4 parallel chunk streams
    nomtp upload movie.mkv --host localhost --port 9000 --token secret_key --parallel 4
    ```

---

## Specification & Compatibility

The protocol is fully specified in [Wire Protocol](protocol.md), enabling cross-platform implementations in Rust, Go, C++, and WebAssembly.
