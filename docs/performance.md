# Performance & Benchmarks

NOMTP is engineered to saturate available bandwidth with minimal CPU and RAM overhead.

---

## Architectural Performance Features

1. **Zero-Copy Streaming**: Avoids allocating full-file memory buffers. Buffering is strictly scoped to single chunk windows (e.g. 1 MB).
2. **Parallel Multiplexing**: Slices files into independent chunk streams over a single TCP connection to avoid Head-of-Line blocking in userland.
3. **Adaptive Chunk Sizing**: Automatically chooses optimal chunk sizes (from 64 KB up to 8 MB) to balance framing overhead vs. resume granularity.
4. **Selective Retransmission**: In high-loss network environments, only corrupted or missing chunks are retransmitted.

---

## Benchmark Tool

NOMTP includes a built-in benchmark harness:

```bash
nomtp benchmark --size-mb 100 --parallel 8
```

Output:
```text
┌───────────────────────────────────────────────┐
│              Benchmark Results                │
├───────────────────┬───────────────────────────┤
│ Metric            │ Value                     │
├───────────────────┼───────────────────────────┤
│ Payload Size      │ 100 MB                    │
│ Parallel Streams  │ 8                         │
│ Upload Duration   │ 0.182 s                   │
│ Throughput        │ 549.45 MB/s (4395.60 Mbps)│
└───────────────────┴───────────────────────────┘
```
