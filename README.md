# FastAPI Scaling Project

A comprehensive system design learning project exploring how to optimize and scale a FastAPI application across 5 orders of magnitude (100 → 1M requests/sec).

**Goal**: Build a FastAPI application with mixed endpoints, establish a baseline, then incrementally optimize at each 10x scaling milestone, documenting bottlenecks, optimizations, and learnings.

---

## Project Structure

```
fast_api_scaling/
├── shared/
│   ├── endpoints_spec.md           # Endpoint definitions & fixed response sizes
│   ├── testing_methodology.md      # Load test strategy, metrics, reproducibility
│   ├── load_test.py                # Python load test harness (asyncio + aiohttp)
│   └── comparison_report.md        # Cross-version metrics & analysis
│
├── v0-baseline/                    # Iteration 0: Baseline (target 100 RPS)
│   ├── app.py                      # Minimal FastAPI (no optimizations)
│   ├── requirements.txt
│   ├── metrics_v0.json             # Aggregated results from 3 runs
│   ├── metrics_v0_run{1,2,3}.json  # Per-run detailed metrics
│   ├── ITERATION_LOG.md            # Profiling, bottleneck, learnings
│   └── changes.md                  # What changed from previous version (N/A for v0)
│
├── v1-1k/                          # Iteration 1: 10x scaling (target 1k RPS)
│   ├── app.py                      # Optimized version
│   ├── requirements.txt
│   ├── metrics_v1.json
│   ├── ITERATION_LOG.md
│   └── changes.md                  # Changes from v0, rationale, results
│
├── v2-10k/                         # Iteration 2: 10k RPS
│   ├── app.py
│   ├── metrics_v2.json
│   ├── ITERATION_LOG.md
│   └── changes.md
│
├── v3-100k/                        # Iteration 3: 100k RPS
│   ├── app.py
│   ├── metrics_v3.json
│   ├── ITERATION_LOG.md
│   └── changes.md
│
├── v4-1m/                          # Iteration 4: 1M RPS
│   ├── app.py
│   ├── metrics_v4.json
│   ├── ITERATION_LOG.md
│   └── changes.md
│
└── README.md                       # This file
```

---

## Quick Start

### 1. Install Dependencies (v0-baseline)

```bash
cd v0-baseline
pip install -r requirements.txt
```

### 2. Run the Baseline Application

```bash
python -m uvicorn app:app --host 0.0.0.0 --port 8000 --workers 1 --reload
```

Output should show:
```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

### 3. Run Load Tests (in another terminal)

From the `v0-baseline/` directory:

```bash
python ../shared/load_test.py --target-rps 100 --duration 60 --runs 3 --version v0
```

This will:
- Execute 3 runs of load testing at 100 RPS
- Warmup for 30 seconds, measure for 60 seconds each run
- Collect metrics: throughput, latency (P50/P95/P99), CPU, memory, response sizes
- Save results to `metrics_v0.json` and detailed `metrics_v0_run{1,2,3}.json`

### 4. Verify Endpoints

Test manually in another terminal:

```bash
# Health check
curl http://localhost:8000/health

# Data retrieval
curl http://localhost:8000/api/data/123

# Compute (CPU-intensive)
curl -X POST http://localhost:8000/api/compute \
  -H "Content-Type: application/json" \
  -d '{"numbers": [1, 2, 3, 4, 5], "operation": "fibonacci", "iterations": 25}'

# API docs
open http://localhost:8000/docs
```

---

## Scaling Iterations

### v0: Baseline (100 RPS target)
**Focus**: Establish baseline metrics and identify bottleneck

**Steps**:
1. Run app with 1 worker
2. Profile with `py-spy` at low load
3. Record baseline metrics
4. Identify #1 bottleneck (likely: Fibonacci recursion, worker saturation, GIL)

**Expected Results**:
- Throughput: ~100 RPS
- P50 Latency: <5ms
- CPU: ~40-50%
- Memory: ~100-150MB

---

### v1: 1k RPS (10x increase)
**Focus**: Address v0 bottleneck via targeted optimization

**Likely Optimizations** (based on profiling):
- Enable `async`/`await` for I/O-bound code  
- Tune worker count (CPU cores + 1-4 extra)
- Connection pooling if DB queries exist
- Hot-path optimization (e.g., faster Fibonacci via memoization)

**Gate**: Achieve 1k RPS with <50% error rate; P99 latency <50ms

---

### v2: 10k RPS
**Focus**: Push beyond v1 bottleneck

**Likely Optimizations**:
- Request batching/pipelining
- Response serialization (ujson, orjson)
- Object pooling to reduce allocations
- Event loop tuning (uvloop)

---

### v3: 100k RPS
**Focus**: Approach single-machine limits

**Likely Optimizations**:
- Zero-copy techniques where possible
- Cython hot paths (critical functions)
- Reduce object creation
- Fine-tune kernel parameters (TCP buffers, FD limits)

---

### v4: 1M RPS
**Focus**: Push to theoretical maximum or identify hard limits

**Expected Outcome**: Hit physical limits (NIC bandwidth, FD limits, or process limits)

---

## How to Document Each Iteration

### 1. Create `ITERATION_LOG.md` (Engineering Notebook)

Example structure:

```markdown
# Iteration v0-baseline

## Profiling Results
- Top hotspot: `fibonacci()` - 45% CPU time
- Second: JSON serialization - 25% CPU time
- Third: Uvicorn event loop - 15% CPU time

## Baseline Metrics
- Throughput: 99.5 RPS (target 100)
- P50 Latency: 5.3ms
- P99 Latency: 28.9ms
- CPU: 45.8% avg, 62.5% peak
- Memory: 130.2MB avg, 158.1MB peak

## Bottleneck Analysis
Single-worker GIL contention on fibonacci recursion. CPU maxes out because Fibonacci(25) 
is pure CPU-bound work (no I/O), and recursion has no parallelization.

## Next Iteration (v1) Plan
1. Try async/await + thread pool for Fibonacci
2. Tune workers to (CPU_cores + 2)
3. Consider JIT compilation (PyPy)
```

### 2. Create `changes.md` (What Changed)

```markdown
# v1: Changes from v0

## Code Changes
- **app.py**: Moved Fibonacci to `asyncio.to_thread()` for parallelization
- **app.py**: Updated compute endpoint to be async
- **requirements.txt**: Added `uvloop` for faster event loop

## Configuration Changes
- **Uvicorn workers**: Increased from 1 to 5 (4 CPU cores + 1)
- **Uvicorn loop**: Switched from default to `uvloop`

## Results
- Throughput: 980 RPS (target 1k) ✓
- P50 Latency: 8.2ms (+3.9ms vs v0, acceptable for 10x load)
- P99 Latency: 45.1ms (+16.2ms)
- CPU: 62.1% avg (higher due to more workers, but proportional)
- Memory: 185.5MB peak (+27.4MB)

## Learnings
- More workers helped, but Fibonacci bottleneck still present
- uvloop improved event loop efficiency by ~5%
- Next: Consider better algorithm or Cython
```

### 3. Verify Metrics in `comparison_report.md`

Add entries to cross-version table as you complete each iteration.

---

## Testing Checklist (Before Marking Iteration Complete)

- [ ] **Endpoints validated**: Each returns correct JSON schema ±5% response size
- [ ] **Load test reproducible**: 2 sequential runs within ±5% of each other
- [ ] **Metrics saved**: `metrics_v{X}.json` exists with all fields populated
- [ ] **Profiling done**: Top 5 hotspots documented in `ITERATION_LOG.md`
- [ ] **Target RPS achieved**: Actual RPS ≥ (target RPS * 0.90), or explain why not
- [ ] **Documentation complete**: `ITERATION_LOG.md` + `changes.md` + explanation of bottleneck
- [ ] **No regressions**: Key metrics (throughput, P99) improve or stay same vs previous iteration

---

## Tools & Utilities

### Load Test Harness (`shared/load_test.py`)

```bash
# Run at 100 RPS for 60s, 3 runs, output to current dir
python ../shared/load_test.py --target-rps 100 --duration 60 --runs 3 --version v0

# Options:
# --target-rps: RPS target (default 100)
# --duration: Measurement window (default 60s)
# --warmup: Warmup duration (default 30s)
# --runs: Number of runs (default 3)
# --output-dir: Where to save metrics JSON (default .)
# --url: FastAPI base URL (default http://localhost:8000)
# --version: Version tag for output files (default v0)
```

### Profiling with py-spy

```bash
# Record CPU profile for 30s of app running at light load
py-spy record --function -d 30 -o profile.svg -- \
  python -m uvicorn app:app --workers 1

# Open profile.svg in browser to visualize flame graph
```

### System Monitoring (during load test)

Included in load test harness; metrics saved in JSON with CPU%, memory, open FDs.

---

## Performance Expectations

| Iteration | Target RPS | Realistic P99 Latency | CPU Utilization | Scaling Factor |
|-----------|-----------|---------------------|-----------------|---|
| v0 | 100 | <30ms | 40-50% | Baseline |
| v1 | 1k | 40-60ms | 70-80% | ~1.5-2x latency increase |
| v2 | 10k | 60-100ms | 80-90% | ~1.5-2x latency increase |
| v3 | 100k | 100-300ms | 95%+ | ~2-3x latency increase (hitting limits) |
| v4 | 1M | ??? | ??? | Hit physical limits |

**Note**: Latency generally increases with load due to queueing; CPU approaches 100% as you push capacity.

---

## System Design Insights (Emerging)

As you iterate, document discoveries:

1. **Bottleneck Evolution**: How do bottlenecks shift across iterations? (CPU → I/O → Network?)
2. **Scaling Limits**: At what point do you hit hard resource limits?
3. **Optimization Trade-offs**: Which optimizations cost memory but save CPU? Vice versa?
4. **Concurrency Patterns**: How many workers/threads optimal? Does it scale with CPU cores?
5. **Serialization Impact**: How much does JSON encoding consume? Is it worth binary formats?

---

## Resources & References

- **FastAPI Docs**: https://fastapi.tiangolo.com/
- **Uvicorn Doc**: https://www.uvicorn.org/
- **py-spy**: https://github.com/benfred/py-spy (profiling)
- **psutil**: https://psutil.readthedocs.io/ (system monitoring)
- **aiohttp**: https://docs.aiohttp.org/ (async HTTP client for load test)

---

## Future Extensions (Phase 5+)

- Docker deployment for consistent test environment
- Multi-machine setup with horizontal scaling
- Database persistence layer (PostgreSQL, Redis)
- HTTP/2 and gRPC endpoints
- Comparison to alternative frameworks (Starlette, Quart, FastAPI+Django)
- Load balancing & reverse proxy tuning (Nginx)
- Kubernetes orchestration

---

## Getting Help

If load tests fail:

1. **Connection refused**: Is app running? `curl http://localhost:8000/health`
2. **High error rate**: Check app logs for exceptions
3. **Metrics unrealistic**: Ensure warmup completed before measurement window
4. **Latency spikes**: Check CPU usage; app might be CPU-throttled by OS
5. **Can't reach target RPS**: You've hit a bottleneck; profile to identify it

---

## Next Steps

1. ✓ Review `shared/endpoints_spec.md` to understand endpoint contracts
2. ✓ Review `shared/testing_methodology.md` to understand metrics definition
3. Run **v0-baseline** and record baseline metrics
4. Profile v0 to identify bottleneck
5. Implement optimizations for v1
6. Repeat for v2-v4
7. Write final analysis in `shared/comparison_report.md`

Good luck! 🚀

