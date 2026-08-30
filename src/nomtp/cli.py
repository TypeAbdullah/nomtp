import asyncio
import os
import sys
import time
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    DownloadColumn,
    Progress,
    SpinnerColumn,
    TextColumn,
    TimeElapsedColumn,
    TimeRemainingColumn,
    TransferSpeedColumn,
)
from rich.table import Table

from nomtp.client import Client
from nomtp.compression import CompressionAlgorithm
from nomtp.config import ClientConfig, ServerConfig
from nomtp.server import Server
from nomtp.transfer import TransferProgress

console = Console()


@click.group()
@click.version_option(version="0.1.1", prog_name="nomtp")
def main() -> None:
    pass


@main.command()
@click.argument("storage_path", type=click.Path(), default="./storage")
@click.option("--host", default="0.0.0.0", help="Host address to bind to")
@click.option("--port", default=9000, type=int, help="Port to listen on")
@click.option("--token", default=None, help="Authentication token required from clients")
@click.option("--tls", is_flag=True, help="Enable TLS encryption")
@click.option("--cert", type=click.Path(exists=True), help="Path to TLS certificate file")
@click.option("--key", type=click.Path(exists=True), help="Path to TLS private key file")
@click.option("--max-conn", default=1024, type=int, help="Maximum concurrent connections")
@click.option("--rate-limit", default=0.0, type=float, help="Global rate limit in MB/s")
def server(
    storage_path: str,
    host: str,
    port: int,
    token: Optional[str],
    tls: bool,
    cert: Optional[str],
    key: Optional[str],
    max_conn: int,
    rate_limit: float,
) -> None:
    config = ServerConfig(
        host=host,
        port=port,
        storage_path=Path(storage_path),
        auth_token=token,
        enable_tls=tls,
        tls_cert_path=Path(cert) if cert else None,
        tls_key_path=Path(key) if key else None,
        max_connections=max_conn,
        global_rate_limit_mb_s=rate_limit,
    )
    srv = Server(config=config)

    console.print(
        Panel.fit(
            f"[bold green]NOMTP Server v1.0.0[/bold green]\n"
            f"Listening on: [cyan]{host}:{port}[/cyan]\n"
            f"Storage root: [yellow]{Path(storage_path).resolve()}[/yellow]\n"
            f"TLS: [magenta]{'Enabled' if tls else 'Disabled'}[/magenta]\n"
            f"Auth: [blue]{'Token configured' if token else 'Public / None'}[/blue]",
            title="NOMTP Daemon",
            border_style="green",
        )
    )

    try:
        asyncio.run(srv.serve_forever())
    except KeyboardInterrupt:
        console.print("\n[bold yellow]Server shutting down gracefully...[/bold yellow]")
        asyncio.run(srv.stop())


@main.command()
@click.argument("local_path", type=click.Path(exists=True))
@click.option("--remote-path", default=None, help="Target path on the server")
@click.option("--host", default="127.0.0.1", help="Server host")
@click.option("--port", default=9000, type=int, help="Server port")
@click.option("--token", default=None, help="Authentication token")
@click.option("--parallel", default=4, type=int, help="Number of concurrent chunk streams")
@click.option("--chunk-size", default=None, type=int, help="Chunk size in bytes")
@click.option("--compression", default="zstd", type=click.Choice(["none", "zstd", "gzip"]))
@click.option("--resume/--no-resume", default=True, help="Enable automatic resumable transfer")
def upload(
    local_path: str,
    remote_path: Optional[str],
    host: str,
    port: int,
    token: Optional[str],
    parallel: int,
    chunk_size: Optional[int],
    compression: str,
    resume: bool,
) -> None:
    src_file = Path(local_path)
    target = remote_path or src_file.name

    cfg = ClientConfig(
        host=host,
        port=port,
        auth_token=token,
        compression=CompressionAlgorithm(compression),
    )
    client = Client(config=cfg)

    async def run_upload() -> None:
        with Progress(
            SpinnerColumn(),
            TextColumn("[bold blue]{task.description}"),
            BarColumn(),
            DownloadColumn(),
            TransferSpeedColumn(),
            TimeRemainingColumn(),
            console=console,
        ) as progress:
            task = progress.add_task(f"Uploading {src_file.name}", total=src_file.stat().st_size)

            def on_progress(p: TransferProgress) -> None:
                progress.update(task, completed=p.bytes_transferred)

            res = await client.upload(
                local_path=src_file,
                remote_path=target,
                parallel=parallel,
                chunk_size=chunk_size,
                resume=resume,
                progress_callback=on_progress,
            )

            progress.update(task, completed=res.total_size)

        if res.dedup_hit:
            console.print(f"[bold green]Transfer skipped (Deduplication match):[/bold green] {target}")
        else:
            console.print(
                f"[bold green]Upload completed successfully:[/bold green] {res.bytes_transferred} bytes in "
                f"{res.duration_sec:.2f}s ({res.speed_bytes_sec / (1024*1024):.2f} MB/s)"
            )

    asyncio.run(run_upload())


@main.command()
@click.argument("remote_path")
@click.argument("local_path", type=click.Path(), required=False)
@click.option("--host", default="127.0.0.1", help="Server host")
@click.option("--port", default=9000, type=int, help="Server port")
@click.option("--token", default=None, help="Authentication token")
@click.option("--parallel", default=4, type=int, help="Number of concurrent streams")
def download(
    remote_path: str,
    local_path: Optional[str],
    host: str,
    port: int,
    token: Optional[str],
    parallel: int,
) -> None:
    target = Path(local_path or Path(remote_path).name)
    cfg = ClientConfig(host=host, port=port, auth_token=token)
    client = Client(config=cfg)

    async def run_download() -> None:
        console.print(f"Downloading [cyan]{remote_path}[/cyan] -> [yellow]{target}[/yellow]")
        res = await client.download(
            remote_path=remote_path,
            local_path=target,
            parallel=parallel,
        )
        console.print(f"[bold green]Download complete:[/bold green] {res.total_size} bytes saved to {target}")

    asyncio.run(run_download())


@main.command()
@click.argument("remote_path", default="")
@click.option("--host", default="127.0.0.1", help="Server host")
@click.option("--port", default=9000, type=int, help="Server port")
@click.option("--token", default=None, help="Authentication token")
def list(remote_path: str, host: str, port: int, token: Optional[str]) -> None:
    cfg = ClientConfig(host=host, port=port, auth_token=token)
    client = Client(config=cfg)

    async def run_list() -> None:
        items = await client.list(remote_path)
        table = Table(title=f"Remote Directory: /{remote_path}")
        table.add_column("Path", style="cyan")
        table.add_column("Type", style="magenta")
        table.add_column("Size", justify="right", style="green")

        for item in items:
            table.add_row(
                item["path"],
                "DIR" if item["is_dir"] else "FILE",
                f"{item['size']:,} bytes" if not item["is_dir"] else "-",
            )
        console.print(table)

    asyncio.run(run_list())


@main.command()
@click.argument("remote_path")
@click.option("--host", default="127.0.0.1", help="Server host")
@click.option("--port", default=9000, type=int, help="Server port")
@click.option("--token", default=None, help="Authentication token")
def stat(remote_path: str, host: str, port: int, token: Optional[str]) -> None:
    cfg = ClientConfig(host=host, port=port, auth_token=token)
    client = Client(config=cfg)

    async def run_stat() -> None:
        res = await client.stat(remote_path)
        if not res.get("exists"):
            console.print(f"[bold red]Not found:[/bold red] {remote_path}")
            return
        table = Table(title=f"Metadata: {remote_path}")
        table.add_column("Property", style="cyan")
        table.add_column("Value", style="green")
        for k, v in res.items():
            table.add_row(k, str(v))
        console.print(table)

    asyncio.run(run_stat())


@main.command()
@click.argument("remote_path")
@click.option("--host", default="127.0.0.1", help="Server host")
@click.option("--port", default=9000, type=int, help="Server port")
@click.option("--token", default=None, help="Authentication token")
def delete(remote_path: str, host: str, port: int, token: Optional[str]) -> None:
    cfg = ClientConfig(host=host, port=port, auth_token=token)
    client = Client(config=cfg)

    async def run_delete() -> None:
        success = await client.delete(remote_path)
        if success:
            console.print(f"[bold green]Deleted:[/bold green] {remote_path}")
        else:
            console.print(f"[bold red]Failed to delete (or file not found):[/bold red] {remote_path}")

    asyncio.run(run_delete())


@main.command()
@click.option("--size-mb", default=25, type=int, help="Test payload size in MB")
@click.option("--parallel", default=4, type=int, help="Concurrency streams")
def benchmark(size_mb: int, parallel: int) -> None:
    import tempfile

    console.print(Panel.fit(f"[bold green]NOMTP Performance Benchmark ({size_mb} MB)[/bold green]"))

    async def run_bench() -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            storage_path = tmp_path / "server_storage"
            storage_path.mkdir()
            test_file = tmp_path / "bench_data.bin"

            # Create test payload
            console.print("[dim]Generating test payload...[/dim]")
            test_bytes = os.urandom(size_mb * 1024 * 1024)
            test_file.write_bytes(test_bytes)

            srv_cfg = ServerConfig(host="127.0.0.1", port=9988, storage_path=storage_path)
            srv = Server(config=srv_cfg)
            await srv.start()

            try:
                client = Client(host="127.0.0.1", port=9988)
                t0 = time.perf_counter()
                res = await client.upload(test_file, "bench_uploaded.bin", parallel=parallel)
                upload_time = time.perf_counter() - t0
                upload_speed = (size_mb) / upload_time

                table = Table(title="Benchmark Results")
                table.add_column("Metric", style="cyan")
                table.add_column("Value", style="green")
                table.add_row("Payload Size", f"{size_mb} MB")
                table.add_row("Parallel Streams", str(parallel))
                table.add_row("Upload Duration", f"{upload_time:.3f} s")
                table.add_row("Throughput", f"{upload_speed:.2f} MB/s ({upload_speed * 8:.2f} Mbps)")
                console.print(table)
            finally:
                await srv.stop()

    asyncio.run(run_bench())


if __name__ == "__main__":
    main()
