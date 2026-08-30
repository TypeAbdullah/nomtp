# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-08-30

### Added
- Initial implementation of the NOMTP/1 binary protocol.
- High-throughput async client and server over TCP + TLS.
- 40-byte fixed header binary framing with CRC16 header verification.
- Native resumable transfers with sparse chunk bitmap ranges.
- Hierarchical Merkle Tree integrity verification with SHA-256 and CRC32C.
- Adaptive chunk sizing (64 KB to 8 MB) based on total transfer volume.
- Streaming compression with Zstandard and Gzip auto-detection.
- Multi-tenant token authentication and permission bitmasks.
- Storage abstraction supporting Filesystem, Memory, and Cloud Object Storage.
- Token-bucket rate limiting and transfer concurrency scheduler.
- Full CLI interface (`nomtp server`, `upload`, `download`, `benchmark`, `stat`, `list`, `delete`).
- Automated test suite covering codec, frames, handshake, upload, download, resume, fuzzing, and failure cases.
- MkDocs documentation website configured for `nomtp.abdullah.dpdns.org`.
- GitHub Actions CI/CD workflows for testing, documentation, and PyPI release.
