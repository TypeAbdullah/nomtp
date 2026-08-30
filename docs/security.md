# Security & Authentication

NOMTP relies on proven cryptography and transport security standards.

---

## 1. Transport Encryption (TLS)

NOMTP supports TLS 1.2 and TLS 1.3 encryption directly over TCP.

```bash
# Start server with TLS
nomtp server ./storage --tls --cert /path/to/cert.pem --key /path/to/key.pem
```

Self-signed certificates can be generated programmatically using `nomtp.security.generate_self_signed_certificate()`.

---

## 2. Authentication & Authorization

Authentication is token-based with permission bitmasks:

- `READ`: Allows downloading files and viewing metadata.
- `WRITE`: Allows uploading files and writing chunks.
- `DELETE`: Allows removing remote objects.
- `LIST`: Allows querying directory entries.
- `ADMIN`: Full administrative control.

```python
from nomtp.security import Authenticator, Permission

auth = Authenticator()
auth.register_token(
    token="producer_token_secret",
    client_id="ingest_pipeline",
    permissions=Permission.WRITE | Permission.READ,
)
```

---

## 3. Path Traversal & Sandboxing

The `FilesystemStorage` engine strictly enforces boundary checks:
- All target paths are resolved relative to the designated root.
- Path traversal sequences (such as `../` or absolute drive roots) raise `StorageError(ErrorCode.INVALID_PATH)`.
- Files during upload are quarantined in `.staging_<transfer_id>` files and only moved via atomic rename once all chunks and Merkle proofs pass verification.
