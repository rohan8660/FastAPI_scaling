# v0-baseline: Changes & Version Notes

## What Changed from Previous Version?

**This is v0-baseline**: No previous optimizations. This is the reference implementation.

All subsequent versions will compare against this baseline.

---

## v0 Implementation Details

### Endpoints Implemented
1. ✓ `GET /health` - Health check (target ~50B)
2. ✓ `GET /api/data/{id}` - In-memory lookup (target ~1000B)
3. ✓ `POST /api/compute` - CPU-intensive Fibonacci (target ~800B)

### Key Characteristics
- **Workers**: 1 (single process/worker mode)
- **Concurrency Model**: Default Uvicorn event loop (asyncio)
- **Serialization**: Default FastAPI JSON encoding
- **Optimization Level**: None - intentionally unoptimized baseline
- **Algorithm**: Recursive Fibonacci(25) without memoization

### Response Schema
All endpoints return fixed-response-size JSON (validated ±5% tolerance):
- Responses deterministic (same input → same output)
- No random variation in response size
- Pre-computed data (1000 items in memory)

---

## Code Characteristics

### Compute Function (Intentional Bottleneck)

```python
def fibonacci(n: int) -> int:
    """Recursive Fibonacci - intentionally unoptimized"""
    if n <= 1:
        return n
    return fibonacci(n - 1) + fibonacci(n - 2)
```

**Why unoptimized?**
- Illustrates algorithm bottleneck clearly
- Serves as optimizable target for v1+ (memoization, threading, JIT)
- Deterministic CPU cost (~12-15ms per request)

---

## Configuration

### Uvicorn Settings (v0)
```bash
python -m uvicorn app:app \
  --host 0.0.0.0 \
  --port 8000 \
  --workers 1                        # Single worker
  --loop auto                        # Default event loop
  --http auto                        # Default HTTP protocol
  --lifespan auto                     # Default lifespan
```

---

## Expected Results (v0-baseline)

Based on design, v0 should exhibit:

| Metric | Expectation | Rationale |
|--------|-------------|-----------|
| RPS at 100 target | ~95-105 | Single worker may not saturate at 100 RPS |
| P50 Latency | <5ms | Simple endpoints, fast I/O |
| P99 Latency | <30ms | Fibonacci(25) ~10-15ms, minor queueing |
| CPU | 40-50% | Fibonacci will saturate single core partially |
| Memory | 100-150MB | Small data set (1000 items), single worker |
| Primary Bottleneck | Fibonacci recursion | 45% CPU expected from profiling |

---

## Known Limitations (Fixed in v1+)

1. **No async Fibonacci**: Entire request blocked during computation (can't serve other requests)
2. **Single worker**: Full GIL contention; can't use multiple cores
3. **No batching**: Each request processed independently
4. **Recursive Fibonacci**: O(2^n) time complexity for Fibonacci(25)
5. **Default JSON serialization**: Not optimized for throughput

---

## How v1 Will Improve

Planned optimizations for next iteration:

1. **Move Fibonacci to thread pool**: Use `asyncio.to_thread()` for parallelization
2. **Increase worker count**: Leverage multiple CPU cores
3. **Event loop optimization**: Try `uvloop` for faster event loop
4. **(Optional) Memoize Fibonacci**: Reduce O(2^n) to O(n)

**Target**: 1k RPS with proportional latency (P99 <50ms acceptable)

---

## Verification (v0 Acceptance)

Before moving to v1, verify v0:

- [ ] App starts without errors
- [ ] All 4 endpoints respond correctly
- [ ] Load test completes 3 runs
- [ ] Metrics JSON files generated
- [ ] Actual RPS ≥ 90 (acceptable variance from target)
- [ ] P99 latency <100ms
- [ ] Error rate <1%
- [ ] Profiling completes and hotspots identified
- [ ] ITERATION_LOG.md filled with findings

---

## Notes for Future Readers

**v0 is intentionally unoptimized**. It represents:
- Starting point for scaling journey
- Clear illustration of algorithm bottlenecks
- Reference point to measure improvement against

**Do not use v0 code in production**. It's designed for benchmarking, not efficiency.

For each subsequent version, refer back to this baseline to quantify improvements.

