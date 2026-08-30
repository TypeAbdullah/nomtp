# Python Client Guide

The NOMTP Python client provides a high-level asynchronous API for managing high-speed file and media transfers.

## Basic Usage

```python
import asyncio
from nomtp import Client, TransferProgress

def on_progress(p: TransferProgress):
    percent = (p.bytes_transferred / p.total_bytes) * 100 if p.total_bytes > 0 else 0
    print(f"[{p.state.value}] {percent:.1f}% @ {p.speed_bytes_sec / (1024*1024):.2f} MB/s")

async def main():
    async with Client(host="127.0.0.1", port=9000, auth_token="secret") as client:
        # Upload
        result = await client.upload(
            local_path="dataset.h5",
            remote_path="data/dataset.h5",
            parallel=4,
            resume=True,
            progress_callback=on_progress,
        )
        print(f"Uploaded in {result.duration_sec:.2f}s ({result.speed_bytes_sec/(1024*1024):.2f} MB/s)")

        # Download
        await client.download(
            remote_path="data/dataset.h5",
            local_path="dataset_downloaded.h5",
            parallel=4,
        )

if __name__ == "__main__":
    asyncio.run(main())
```
