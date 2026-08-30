import asyncio
import os
import tempfile
from pathlib import Path
import pytest
from nomtp.client import Client
from nomtp.config import ClientConfig, ServerConfig
from nomtp.server import Server
from nomtp.storage import FilesystemStorage


@pytest.mark.asyncio
async def test_file_upload_and_metadata():
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        server_storage = tmp_path / "server_storage"
        server_storage.mkdir()
        client_dir = tmp_path / "client_data"
        client_dir.mkdir()

        # Create 5MB test file
        test_file = client_dir / "sample.dat"
        test_payload = os.urandom(5 * 1024 * 1024)
        test_file.write_bytes(test_payload)

        server_cfg = ServerConfig(host="127.0.0.1", port=9102, storage_path=server_storage)
        server = Server(config=server_cfg)
        await server.start()

        try:
            client_cfg = ClientConfig(host="127.0.0.1", port=9102)
            async with Client(config=client_cfg) as client:
                res = await client.upload(test_file, "remote_sample.dat", parallel=4)
                assert res.bytes_transferred == len(test_payload)
                assert res.total_size == len(test_payload)

                # Verify remote stat
                stat_res = await client.stat("remote_sample.dat")
                assert stat_res.get("exists") is True
                assert stat_res.get("size") == len(test_payload)

                # Verify remote list
                items = await client.list()
                paths = [i["path"] for i in items]
                assert "remote_sample.dat" in paths

                # Test deduplication on re-upload
                dedup_res = await client.upload(test_file, "remote_sample_copy.dat", parallel=4)
                assert dedup_res.dedup_hit is True
        finally:
            await server.stop()
