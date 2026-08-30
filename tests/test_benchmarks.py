import asyncio
import os
import tempfile
import time
from pathlib import Path
import pytest
from nomtp.client import Client
from nomtp.config import ClientConfig, ServerConfig
from nomtp.server import Server


@pytest.mark.asyncio
async def test_transfer_throughput_benchmark():
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        server_storage = tmp_path / "server_storage"
        server_storage.mkdir()
        client_dir = tmp_path / "client_data"
        client_dir.mkdir()

        test_file = client_dir / "bench_10mb.dat"
        payload_size = 10 * 1024 * 1024
        test_file.write_bytes(os.urandom(payload_size))

        server_cfg = ServerConfig(host="127.0.0.1", port=9104, storage_path=server_storage)
        server = Server(config=server_cfg)
        await server.start()

        try:
            client_cfg = ClientConfig(host="127.0.0.1", port=9104)
            async with Client(config=client_cfg) as client:
                t0 = time.perf_counter()
                res = await client.upload(test_file, "bench_10mb.dat", parallel=4)
                elapsed = time.perf_counter() - t0
                speed_mb_s = (payload_size / (1024 * 1024)) / elapsed

                assert res.bytes_transferred == payload_size
                assert speed_mb_s > 1.0  # basic sanity threshold
        finally:
            await server.stop()
