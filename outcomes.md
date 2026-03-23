# FastAPI Scaling Project - Outcomes & Improvements

## Project Overview

This project demonstrates systematic scaling of a FastAPI application across 5 orders of magnitude (100 → 1M requests/sec). Each iteration builds on the previous, profiling bottlenecks and applying targeted optimizations while maintaining fixed-response-size endpoints for reproducible benchmarking.

**Current Status**: v0-baseline completed with initial metrics. Ready for v1-1k optimizations.

---

## Current Outcomes (v0-baseline)

### Metrics Summary
- **Target RPS**: 100
- **Actual RPS**: 95.0 (95% of target)
- **Latency**:
  - P50: 54.6ms
  - P95: 244.6ms
  - P99: 906.1ms
  - Max: 2817ms
- **Error Rate**: 5.03%
- **Resource Usage**:
  - CPU Avg: 0.2%
  - CPU Peak: 16.6%
  - Memory Avg: 48.8MB
  - Memory Peak: 51.5MB

### Key Observations
1. **Near-target throughput**: Achieved 95 RPS with low CPU utilization, indicating the system is not fully saturated at this load level.
2. **High tail latency**: P99 at 906ms suggests occasional long response times, likely due to blocking operations or queueing.
3. **Error rate concerns**: 5% error rate indicates potential issues with request handling, timeouts, or server capacity.
4. **Low resource consumption**: CPU and memory usage is minimal, suggesting room for optimization before hitting hardware limits.

### Bottleneck Analysis
- **Primary bottleneck**: Likely the recursive Fibonacci computation in `/api/compute` endpoint, which blocks the event loop and prevents concurrent request processing.
- **Secondary issues**: Single worker configuration limits parallelism; no async optimizations applied.
- **System state**: CPU-bound operations are not fully utilizing available cores.

---

## How to Improve (Next Steps)

### Immediate Improvements (v1-1k: 10x Scaling)

#### 1. Async Computation Offloading
**Problem**: Fibonacci recursion blocks the event loop.
**Solution**: Move computation to background thread using `asyncio.to_thread()`.
```python
# In v1-1k/app.py
@app.post("/api/compute")
async def compute(request: ComputeRequest) -> ComputeResponse:
    results = await asyncio.to_thread(compute_fibonacci_blocking, request)
    return ComputeResponse(...)
```

**Expected Impact**: 3-5x improvement in concurrent request handling.

#### 2. Increase Worker Count
**Problem**: Single worker limits parallelism.
**Solution**: Scale to multiple workers (CPU cores + 1-2 extra).
```bash
python -m uvicorn app:app --workers 5 --host 0.0.0.0 --port 8000
```

**Expected Impact**: Leverage multiple CPU cores for better throughput.

#### 3. Event Loop Optimization
**Problem**: Default asyncio may be slower than alternatives.
**Solution**: Use `uvloop` for faster event loop.
```python
# Add to requirements.txt: uvloop
import uvloop
asyncio.set_event_loop_policy(uvloop.EventLoopPolicy())
```

**Expected Impact**: 5-10% efficiency gain.

#### 4. Algorithm Optimization
**Problem**: O(2^n) recursive Fibonacci is inefficient.
**Solution**: Implement memoization or iterative approach.
```python
@lru_cache(maxsize=None)
def fibonacci(n: int) -> int:
    # Memoized version
```

**Expected Impact**: Significant reduction in computation time per request.

### Medium-term Improvements (v2-10k, v3-100k)

#### 5. Response Serialization Tuning
- Switch to `orjson` for faster JSON encoding/decoding.
- Pre-allocate response objects to reduce allocations.

#### 6. Connection Pooling & HTTP Tuning
- Implement connection pooling for any external calls.
- Tune HTTP server settings (keep-alive, buffer sizes).

#### 7. Caching Strategies
- Add in-memory caching for frequently accessed data.
- Consider Redis for distributed caching in later iterations.

#### 8. Profiling & Monitoring
- Use `py-spy` for detailed CPU profiling.
- Add application-level metrics (request counts, error rates).

### Long-term Improvements (v4-1M, Phase 5+)

#### 9. Horizontal Scaling
- Deploy to multiple instances with load balancer.
- Use Kubernetes for orchestration.

#### 10. Advanced Optimizations
- Cython compilation for hot paths.
- gRPC endpoints for binary protocols.
- Database integration (PostgreSQL, Redis) for persistence testing.

---

## System Design Learnings

### Scaling Patterns Observed
1. **Algorithm limits first**: v0 shows that inefficient algorithms (Fibonacci recursion) create bottlenecks before hardware limits.
2. **Concurrency matters**: Single-threaded blocking operations severely limit throughput.
3. **Tail latency is critical**: P99 latency indicates SLA compliance issues even at moderate loads.
4. **Resource efficiency**: Low CPU usage suggests optimization opportunities before saturation.

### Key Principles Demonstrated
- **Profile-driven optimization**: Use tools like `py-spy` to identify real bottlenecks.
- **Incremental scaling**: 10x jumps allow clear measurement of improvement impact.
- **Fixed workloads**: Deterministic response sizes enable reproducible benchmarking.
- **End-to-end measurement**: Include client-side metrics (latency, errors) in analysis.

### Trade-offs Identified
- **Performance vs. Complexity**: Async/threading adds complexity but enables concurrency.
- **Memory vs. Speed**: Caching improves speed but increases memory usage.
- **Development vs. Production**: Optimizations may complicate code maintenance.

---

## Expected Outcomes by Iteration

| Iteration | Target RPS | Expected Improvements | Key Optimizations |
|-----------|------------|----------------------|-------------------|
| v0 (Current) | 100 | Baseline | None |
| v1-1k | 1,000 | Async, workers, algorithm | Thread pools, memoization |
| v2-10k | 10,000 | Serialization, pooling | orjson, connection tuning |
| v3-100k | 100,000 | Caching, advanced tuning | Redis, Cython |
| v4-1M | 1,000,000 | Horizontal scaling | Load balancing, clustering |

---

## How to Continue

1. **Implement v1 optimizations** in `v1-1k/app.py`
2. **Run load tests** at 1k RPS target
3. **Profile and document** in `v1-1k/ITERATION_LOG.md`
4. **Repeat** for subsequent iterations
5. **Update this file** with new outcomes

### Tools for Improvement
- **Profiling**: `py-spy record --function -d 30 -o profile.svg -- python -m uvicorn app:app`
- **Load Testing**: `python ../shared/load_test.py --target-rps 1000 --version v1`
- **Monitoring**: Check CPU/memory during tests

---

## Success Metrics

- **Throughput**: Achieve ≥90% of target RPS
- **Latency**: P99 < target SLA (e.g., <50ms for v1)
- **Errors**: <1% error rate
- **Resources**: Efficient CPU/memory usage
- **Scalability**: Clear 10x improvements between iterations

---

## Contributing & Next Steps

This project serves as a learning framework for system design and performance optimization. Each iteration builds knowledge incrementally.

**Next Action**: Implement v1 optimizations and re-run load tests to validate improvements.

For questions or contributions, refer to the detailed documentation in each version directory.