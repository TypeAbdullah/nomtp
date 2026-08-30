# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-08-30

### Added
- Initial beta release of the NOMTP/1 binary media transfer protocol.
- Asynchronous client and server over TCP with optional TLS 1.3 encryption.
- Compact 38-byte fixed header binary framing with CRC16 header verification.
- Native resumability with sparse chunk bitmap ranges and persistent disk journaling.
- Hierarchical Merkle Tree integrity verification with SHA-256 and CRC32C chunk checksums.
- Dynamic adaptive chunk sizing (64 KB to 8 MB).
- Streaming compression with Zstandard and Gzip auto-detection.
- Multi-tenant token authentication and permission bitmasks (`READ`, `WRITE`, `DELETE`, `LIST`, `ADMIN`).
- Storage backend abstraction supporting Filesystem, Memory, and S3/R2 Object Storage adapters.
- Token-bucket rate limiting and transfer concurrency scheduling.
- CLI application (`nomtp`) with subcommands: `server`, `upload`, `download`, `stat`, `list`, `delete`, `benchmark`.
- MkDocs documentation website configured for `nomtp.abdullah.dpdns.org`.
- GitHub Actions CI/CD workflows for testing, documentation deployment, and PyPI release.
