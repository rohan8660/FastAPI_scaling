# v2-10k: Changes from v1-1k

**Target**: 10k RPS (10x increase from v1)  
**Status**: ⏳ Pending v1 completion

---

## Optimizations Planned

Based on v1 profiling, planned optimizations for v2:

### 1. Optimize Fibonacci Algorithm
- [ ] Add memoization to reduce O(2^n) to O(n)
- [ ] Or switch to LRU cache
- [ ] Expected impact: 5-10x faster fibonacci computation

### 2. Response Serialization Optimization
- [ ] Replace default JSON with `orjson` (faster serialization)
- [ ] Expected impact: 10-15% throughput improvement

### 3. Fine-tune Worker Count
- [ ] Experiment with more workers (CPU cores + N extra)
- [ ] Measure optimal worker count for 10k RPS

### 4. Reduce Object Allocations
- [ ] Object pooling for frequently created objects
- [ ] Preallocate response templates

---

## Expected Results

| Metric | v1 | v2 Target | Change |
|--------|----|----|--------|
| RPS | 1,000 | 10,000 | 10x |
| P99 Latency | ~50ms | <100ms | Acceptable growth |
| CPU (avg) | ~75% | ~85-90% | Higher load |
| Memory | ~220MB | ~300-350MB | Growth proportional |

---

## Status

⏳ Awaiting v1 completion and profiling results

