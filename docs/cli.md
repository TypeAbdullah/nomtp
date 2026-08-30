# CLI Reference

NOMTP includes a command-line interface with interactive progress bars, tables, and diagnostics.

```bash
nomtp [OPTIONS] COMMAND [ARGS]...
```

## Commands

### `server`
Starts the NOMTP server daemon.
```bash
nomtp server [STORAGE_PATH] [OPTIONS]
```
- `--host TEXT`: Bind address (default `0.0.0.0`)
- `--port INTEGER`: Bind port (default `9000`)
- `--token TEXT`: Authentication token required
- `--tls`: Enable TLS encryption
- `--cert PATH`: Path to certificate PEM
- `--key PATH`: Path to private key PEM
- `--max-conn INTEGER`: Maximum concurrent connections (default `1024`)
- `--rate-limit FLOAT`: Global rate limit in MB/s

### `upload`
Uploads a file to remote storage.
```bash
nomtp upload LOCAL_PATH [OPTIONS]
```
- `--remote-path TEXT`: Target filename/path on server
- `--host TEXT`: Server host (default `127.0.0.1`)
- `--port INTEGER`: Server port (default `9000`)
- `--token TEXT`: Auth token
- `--parallel INTEGER`: Number of parallel chunk streams (default `4`)
- `--compression [none|zstd|gzip]`: Compression algorithm (default `zstd`)
- `--resume/--no-resume`: Enable resumable transfer (default True)

### `download`
Downloads a remote object.
```bash
nomtp download REMOTE_PATH [LOCAL_PATH] [OPTIONS]
```

### `stat`
Displays metadata and sizes for a remote file.
```bash
nomtp stat REMOTE_PATH [OPTIONS]
```

### `list`
Lists remote files and directories.
```bash
nomtp list [REMOTE_PATH] [OPTIONS]
```

### `delete`
Deletes a remote file or folder.
```bash
nomtp delete REMOTE_PATH [OPTIONS]
```

### `benchmark`
Runs an end-to-end local throughput benchmark.
```bash
nomtp benchmark --size-mb 50 --parallel 4
```
