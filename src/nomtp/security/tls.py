import datetime
import ipaddress
import ssl
from pathlib import Path
from typing import Optional
from cryptography import x509
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID


def create_server_ssl_context(
    cert_path: str | Path,
    key_path: str | Path,
    ca_cert_path: Optional[str | Path] = None,
    require_client_cert: bool = False,
) -> ssl.SSLContext:
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(certfile=str(cert_path), keyfile=str(key_path))

    if require_client_cert and ca_cert_path:
        ctx.verify_mode = ssl.CERT_REQUIRED
        ctx.load_verify_locations(cafile=str(ca_cert_path))
    else:
        ctx.verify_mode = ssl.CERT_NONE

    return ctx


def create_client_ssl_context(
    verify_cert: bool = True,
    ca_cert_path: Optional[str | Path] = None,
    client_cert_path: Optional[str | Path] = None,
    client_key_path: Optional[str | Path] = None,
) -> ssl.SSLContext:
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2

    if verify_cert:
        ctx.verify_mode = ssl.CERT_REQUIRED
        ctx.check_hostname = True
        if ca_cert_path:
            ctx.load_verify_locations(cafile=str(ca_cert_path))
        else:
            ctx.load_default_certs()
    else:
        ctx.verify_mode = ssl.CERT_NONE
        ctx.check_hostname = False

    if client_cert_path and client_key_path:
        ctx.load_cert_chain(certfile=str(client_cert_path), keyfile=str(client_key_path))

    return ctx


def generate_self_signed_certificate(
    cert_path: str | Path,
    key_path: str | Path,
    hostname: str = "localhost",
) -> None:
    key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
        backend=default_backend(),
    )

    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COMMON_NAME, hostname),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "NOMTP Protocol"),
    ])

    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.datetime.now(datetime.timezone.utc))
        .not_valid_after(datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=365))
        .add_extension(
            x509.SubjectAlternativeName([
                x509.DNSName(hostname),
                x509.IPAddress(ipaddress.IPv4Address("127.0.0.1")),
            ]),
            critical=False,
        )
        .sign(key, hashes.SHA256(), default_backend())
    )

    cert_p = Path(cert_path)
    cert_p.parent.mkdir(parents=True, exist_ok=True)
    cert_p.write_bytes(cert.public_bytes(serialization.Encoding.PEM))

    key_p = Path(key_path)
    key_p.parent.mkdir(parents=True, exist_ok=True)
    key_p.write_bytes(
        key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption(),
        )
    )
