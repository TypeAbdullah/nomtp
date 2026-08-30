import hmac
import time
from dataclasses import dataclass, field
from typing import Optional

from nomtp.errors import AuthenticationError, ErrorCode
from nomtp.security.permissions import Permission


@dataclass
class AuthIdentity:
    client_id: str
    permissions: Permission = Permission.ALL
    token: str = ""
    created_at: float = field(default_factory=time.time)
    expires_at: Optional[float] = None
    rate_limit_bytes_sec: float = 0.0
    max_active_transfers: int = 16


class Authenticator:
    def __init__(self, default_token: Optional[str] = None) -> None:
        self.identities: dict[str, AuthIdentity] = {}
        if default_token:
            self.register_token(
                token=default_token,
                client_id="default_user",
                permissions=Permission.ALL,
            )

    def register_token(
        self,
        token: str,
        client_id: str,
        permissions: Permission = Permission.ALL,
        expires_at: Optional[float] = None,
        rate_limit_bytes_sec: float = 0.0,
    ) -> None:
        self.identities[token] = AuthIdentity(
            client_id=client_id,
            permissions=permissions,
            token=token,
            expires_at=expires_at,
            rate_limit_bytes_sec=rate_limit_bytes_sec,
        )

    def authenticate_token(self, token: str) -> AuthIdentity:
        if not self.identities:
            return AuthIdentity(client_id="anonymous", permissions=Permission.ALL)

        if not token:
            raise AuthenticationError("Missing authentication token", code=ErrorCode.UNAUTHORIZED)

        for stored_token, identity in self.identities.items():
            if hmac.compare_digest(stored_token, token):
                if identity.expires_at and time.time() > identity.expires_at:
                    raise AuthenticationError("Authentication token expired", code=ErrorCode.AUTH_EXPIRED)
                return identity

        raise AuthenticationError("Invalid authentication token", code=ErrorCode.AUTH_FAILED)
