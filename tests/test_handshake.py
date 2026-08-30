import asyncio
from pathlib import Path
import pytest
from nomtp.client import Client
from nomtp.config import ClientConfig, ServerConfig
from nomtp.server import Server
from nomtp.storage import MemoryStorage


@pytest.mark.asyncio
async def test_client_server_handshake():
    storage = MemoryStorage()
    server_cfg = ServerConfig(host="127.0.0.1", port=9101, auth_token="secret_token")
    server = Server(config=server_cfg, storage=storage)
    await server.start()

    try:
        client_cfg = ClientConfig(host="127.0.0.1", port=9101, auth_token="secret_token")
        async with Client(config=client_cfg) as client:
            assert client._is_connected
            assert client._session_id is not None
            assert "resume" in client._server_capabilities
    finally:
        await server.stop()
