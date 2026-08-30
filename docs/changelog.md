# Changelog

All notable changes to the NOMTP protocol and Python implementation are documented here.

## [1.0.0] - 2026-08-30

### Added
- Standardized NOMTP/1 binary wire format and frame decoder.
- High-throughput asynchronous TCP+TLS client and server.
- Native sparse chunk resume engine and disk state journal.
- Hierarchical Merkle Tree integrity verification.
- Content-addressed pre-transfer deduplication.
- Adaptive chunk sizing (64 KB to 8 MB).
- Zstandard & Gzip streaming compression.
- Security layer with token authentication and permission bitmasks.
- Storage backends: Filesystem, Memory, Object Storage adapter.
- CLI application (`nomtp`) with rich progress monitoring.
- Official documentation site configured for `nomtp.abdullah.dpdns.org`.
