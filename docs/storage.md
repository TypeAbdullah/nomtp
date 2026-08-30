# Storage Backends

NOMTP provides a clean storage abstraction (`StorageBackend`) decoupling the transfer protocol from the physical persistence medium.

---

## 1. FilesystemStorage

Default local filesystem engine.
- Quarantines partial transfers in `.staging_<transfer_id>` files.
- Executes an atomic file replacement upon transfer completion.
- Supports random-access sparse chunk writes.

```python
from nomtp.storage import FilesystemStorage

storage = FilesystemStorage("/data/transfers")
```

---

## 2. MemoryStorage

In-memory storage provider suited for fast unit tests, volatile data staging, and in-memory pipelines.

```python
from nomtp.storage import MemoryStorage

storage = MemoryStorage()
```

---

## 3. ObjectStorageAdapter

Integration adapter for Amazon S3, Cloudflare R2, and MinIO object storage services.

```python
from nomtp.storage import ObjectStorageAdapter

storage = ObjectStorageAdapter(bucket_name="media-archive", endpoint_url="https://s3.us-east-1.amazonaws.com")
```
