# NOMTP Roadmap

## v1.0.0 (Current Release)
- :white_check_mark: Full NOMTP/1 binary framing & 38-byte wire header
- :white_check_mark: Parallel multiplexed chunk streams
- :white_check_mark: Sparse chunk resume engine with persistent disk journaling
- :white_check_mark: Merkle Tree integrity verification (CRC32C + SHA-256)
- :white_check_mark: Zstandard & Gzip streaming compression
- :white_check_mark: Content-addressed deduplication
- :white_check_mark: Storage abstraction (Filesystem, Memory, Object Storage)
- :white_check_mark: Multi-tenant token authentication & permission bitmasks
- :white_check_mark: Complete CLI & Python Async API
- :white_check_mark: Automated documentation site on custom domain (`nomtp.abdullah.dpdns.org`)

## v1.1.0 (Upcoming)
- :hourglass: Native QUIC transport implementation using `aioquic`
- :hourglass: Connection migration over mobile/Wi-Fi transitions
- :hourglass: Prometheus-compatible telemetry exporter

## v2.0.0 (Future Architecture)
- :bulb: Distributed multi-node transfer routing
- :bulb: Multi-language SDKs: Rust (`nomtp-rs`), Go (`nomtp-go`), WebAssembly (`nomtp-wasm`)
- :bulb: Peer-to-peer federated mesh transfer mode
