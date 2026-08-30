# Python Server Guide

The NOMTP Server daemon is fully asynchronous, supporting TLS encryption, quota management, rate limiting, and zero-downtime transfer journaling.

## Running in Python

```python
import asyncio
from pathlib import Path
from nomtp import Server, ServerConfig
from nomtp.storage import FilesystemStorage

async def run_server():
    config = ServerConfig(
        host="0.0.0.0",
        port=9000,
        storage_path=Path("./storage"),
        auth_token="my_token",
        enable_tls=False,
        max_connections=1024,
        global_rate_limit_mb_s=0.0,
    )
    server = Server(config=config)
    await server.serve_forever()

if __name__ == "__main__":
    asyncio.run(run_server())
```

## Running via CLI

```bash
nomtp server ./storage --port 9000 --token my_token --max-conn 512
```
