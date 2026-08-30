import tempfile
from pathlib import Path
import pytest
from nomtp.errors import AuthenticationError, StorageError
from nomtp.security import (
    Authenticator,
    Permission,
    QuotaConfig,
    QuotaManager,
    generate_self_signed_certificate,
)
from nomtp.storage import FilesystemStorage


def test_authenticator_token_validation():
    auth = Authenticator()
    auth.register_token("token_alpha", "user_alpha", Permission.READ | Permission.WRITE)

    ident = auth.authenticate_token("token_alpha")
    assert ident.client_id == "user_alpha"
    assert ident.permissions & Permission.READ
    assert ident.permissions & Permission.WRITE
    assert not (ident.permissions & Permission.ADMIN)

    with pytest.raises(AuthenticationError):
        auth.authenticate_token("invalid_token")


def test_path_traversal_defense():
    with tempfile.TemporaryDirectory() as tmp_dir:
        storage = FilesystemStorage(tmp_dir)

        # Attempting directory traversal
        with pytest.raises(StorageError):
            storage._resolve_safe_path("../../../etc/passwd")

        with pytest.raises(StorageError):
            storage._resolve_safe_path("..\\..\\windows\\system32")


def test_certificate_generator():
    with tempfile.TemporaryDirectory() as tmp_dir:
        cert_path = Path(tmp_dir) / "test.crt"
        key_path = Path(tmp_dir) / "test.key"

        generate_self_signed_certificate(cert_path, key_path, hostname="localhost")
        assert cert_path.exists()
        assert key_path.exists()
        assert b"BEGIN CERTIFICATE" in cert_path.read_bytes()
        assert b"BEGIN RSA PRIVATE KEY" in key_path.read_bytes()
