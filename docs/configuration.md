# Configuration Reference

NOMTP uses structured dataclasses for configuring both client and server instances.

## Client Configuration (`ClientConfig`)

| Option | Type | Default | Description |
|---|---|---|---|
| `host` | `str` | `"127.0.0.1"` | Remote server hostname or IP |
| `port` | `int` | `9000` | Remote port |
| `auth_token` | `str` | `None` | Optional token for authentication |
| `enable_tls` | `bool` | `False` | Enable TLS 1.3 encryption |
| `tls_verify` | `bool` | `True` | Validate server certificates |
| `chunk_size` | `int` | `1,048,576` | Default chunk size (1 MB) |
| `parallel_streams` | `int` | `4` | Concurrency factor |
| `compression` | `str` | `"zstd"` | Payload compression method |
| `timeout` | `float` | `30.0` | Request timeout in seconds |

## Server Configuration (`ServerConfig`)

| Option | Type | Default | Description |
|---|---|---|---|
| `host` | `str` | `"0.0.0.0"` | Bind address |
| `port` | `int` | `9000` | Bind port |
| `storage_path` | `Path` | `"./storage"` | Root filesystem directory |
| `auth_token` | `str` | `None` | Default access token |
| `enable_tls` | `bool` | `False` | Enable TLS |
| `max_connections` | `int` | `1024` | Connection pool ceiling |
| `max_transfers` | `int` | `128` | Concurrency ceiling |
| `global_rate_limit_mb_s` | `float` | `0.0` | Token-bucket bandwidth cap |
| `enable_dedup` | `bool` | `True` | Pre-transfer SHA-256 deduplication |
