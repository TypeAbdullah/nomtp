"""Simple NOMTP backend server for local testing."""

import asyncio
from pathlib import Path
from nomtp import Server, ServerConfig
from nomtp.storage import FilesystemStorage


async def main() -> None:
    storage_dir = Path("./storage_test").resolve()
    storage_dir.mkdir(exist_ok=True)

    config = ServerConfig(
        host="127.0.0.1",
        port=9000,
        storage_path=storage_dir,
        auth_token="test_secret_token",
        enable_tls=False,
        max_connections=128,
        max_transfers=32,
        enable_dedup=True,
    )

    print("=" * 60)
    print("[*] NOMTP Test Server Starting")
    print(f"[*] Address:       tcp://{config.host}:{config.port}")
    print(f"[*] Storage Root:  {storage_dir}")
    print(f"[*] Auth Token:    {config.auth_token}")
    print("=" * 60)

    server = Server(config=config)

    try:
        await server.serve_forever()
    except (KeyboardInterrupt, asyncio.CancelledError):
        print("\n[*] Shutting down NOMTP Server...")
        await server.stop()


if __name__ == "__main__":
    asyncio.run(main())
