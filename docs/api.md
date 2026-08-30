# Python API Reference

## `nomtp.Client`

```python
class Client:
    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 9000,
        auth_token: Optional[str] = None,
        config: Optional[ClientConfig] = None,
    )
```

### Methods

#### `async upload(local_path, remote_path, resume=True, parallel=4, chunk_size=None, verify=True, priority=StreamPriority.NORMAL, progress_callback=None) -> TransferResult`
Uploads a local file to the remote NOMTP server.

#### `async download(remote_path, local_path, resume=True, parallel=4, verify=True, progress_callback=None) -> TransferResult`
Downloads a remote object to a local path.

#### `async stat(remote_path: str) -> dict[str, Any]`
Fetches remote object metadata (size, existence, modified date).

#### `async list(remote_path: str = "") -> list[dict[str, Any]]`
Lists objects under the given remote prefix.

#### `async delete(remote_path: str) -> bool`
Deletes a remote object.

---

## `nomtp.Server`

```python
class Server:
    def __init__(
        self,
        config: Optional[ServerConfig] = None,
        storage: Optional[StorageBackend] = None,
    )
```

### Methods

#### `async start() -> None`
Starts the async server listener.

#### `async stop() -> None`
Gracefully stops the server listener and closes active connections.

#### `async serve_forever() -> None`
Blocks until server shutdown.

---

## `nomtp.MerkleTree`

```python
class MerkleTree:
    def __init__(self, leaf_hashes: Optional[Sequence[str]] = None)
    def add_leaf(self, leaf_hash: str) -> None
    @property
    def root(self) -> str
    def get_proof(self, index: int) -> list[tuple[str, str]]
    @staticmethod
    def verify_proof(leaf_hash: str, proof: list[tuple[str, str]], expected_root: str) -> bool
```
