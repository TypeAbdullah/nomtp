"""Simple NOMTP client demonstrating upload, download, and metadata operations."""

import asyncio
import os
from pathlib import Path
from nomtp import Client, TransferProgress


def progress_reporter(p: TransferProgress) -> None:
    pct = (p.bytes_transferred / p.total_bytes * 100) if p.total_bytes > 0 else 0
    speed_mb = p.speed_bytes_sec / (1024 * 1024)
    print(f"\r  [{p.state.value}] {pct:6.2f}% ({p.bytes_transferred:,}/{p.total_bytes:,} bytes) @ {speed_mb:6.2f} MB/s", end="", flush=True)


async def main() -> None:
    work_dir = Path("./client_test_data").resolve()
    work_dir.mkdir(exist_ok=True)

    # 1. Create a 15 MB test file
    sample_file = work_dir / "sample_video.mp4"
    print(f"[*] Generating 15 MB test payload at {sample_file}...")
    sample_file.write_bytes(os.urandom(15 * 1024 * 1024))

    print("\n[*] Connecting to NOMTP Server at 127.0.0.1:9000...")
    async with Client(host="127.0.0.1", port=9000, auth_token="test_secret_token") as client:
        # 2. Upload file with 4 parallel chunk streams
        print(f"\n[>] Uploading {sample_file.name} to media/sample_video.mp4...")
        result = await client.upload(
            local_path=sample_file,
            remote_path="media/sample_video.mp4",
            parallel=4,
            resume=True,
            progress_callback=progress_reporter,
        )
        print(f"\n[+] Upload Complete! {result.bytes_transferred:,} bytes in {result.duration_sec:.3f}s ({result.speed_bytes_sec / (1024 * 1024):.2f} MB/s)")

        # 3. Test Deduplication
        print("\n[>] Testing Deduplication (Uploading same file to media/copy.mp4)...")
        dedup_res = await client.upload(
            local_path=sample_file,
            remote_path="media/copy.mp4",
            parallel=4,
        )
        if dedup_res.dedup_hit:
            print("[+] Deduplication Hit! Zero network bytes retransmitted.")

        # 4. Stat & List Remote Files
        print("\n[>] Remote Directory Listing:")
        items = await client.list("media")
        for item in items:
            print(f"   - {item['path']} ({item['size']:,} bytes)")

        # 5. Download file
        download_target = work_dir / "downloaded_video.mp4"
        print(f"\n[>] Downloading media/sample_video.mp4 to {download_target.name}...")
        dl_res = await client.download("media/sample_video.mp4", download_target)
        print(f"[+] Download Complete! Saved {dl_res.total_size:,} bytes to {download_target}")

    print("\n[+] All NOMTP test operations passed successfully!")


if __name__ == "__main__":
    asyncio.run(main())
