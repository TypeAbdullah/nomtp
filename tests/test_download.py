import asyncio
import os
import tempfile
from pathlib import Path
import pytest
from nomtp.client import Client
from nomtp.config import ClientConfig, ServerConfig
from nomtp.server import Server


@pytest.mark.asyncio
async def test_file_download():
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        server_storage = tmp_path / "server_storage"
        server_storage.mkdir()
        client_dir = tmp_path / "client_data"
        client_dir.mkdir()

        # Seed file on server directly
        remote_file = server_storage / "movie.mp4"
        test_payload = os.urandom(2 * 1024 * 1024)
        remote_file.write_bytes(test_payload)

        server_cfg = ServerConfig(host="127.0.0.1", port=9103, storage_path=server_storage)
        server = Server(config=server_cfg)
        await server.start()

        try:
            client_cfg = ClientConfig(host="127.0.0.1", port=9103)
            async with Client(config=client_cfg) as client:
                downloaded_file = client_dir / "downloaded_movie.mp4"
                res = await client.download("movie.mp4", downloaded_file)
                assert downloaded_file.exists()
                assert downloaded_file.stat().st_size == len(test_payload)
                assert res.total_size == len(test_payload)
        finally:
            await server.stop()
