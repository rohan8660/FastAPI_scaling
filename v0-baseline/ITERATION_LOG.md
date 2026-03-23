# Iteration v0-baseline: Engineering Notebook

Date: [Date]  
Target RPS: 100  
Status: ⏳ In Progress

---

## Iteration Goal

Establish baseline metrics and identify primary bottleneck(s) that limit throughput at 100 RPS.

**Success Criteria**:
- [ ] Achieve 100 RPS (actual RPS ≥ 90)
- [ ] Collect complete metrics (throughput, latency percentiles, CPU, memory)
- [ ] Profile hotspots (top 5 functions by CPU time)
- [ ] Identify #1 bottleneck for next iteration

---

## Launch Commands

**Terminal 1: Start Application**
```bash
python -m uvicorn app:app --host 0.0.0.0 --port 8000 --workers 1 --reload
```

**Terminal 2: Run Load Test**
```bash
# From v0-baseline/ directory
python ../shared/load_test.py \
  --target-rps 100 \
  --duration 60 \
  --warmup 30 \
  --runs 3 \
  --version v0 \
  --output-dir .
```

**Terminal 3: Profile (optional, for detailed hotspot analysis)**
```bash
py-spy record --function -d 30 -o profile_v0.svg -- \
  python -m uvicorn app:app --workers 1
```

---

## Baseline Metrics (After Load Test)

Run load test 3 times, aggregate results. Fill in actual values:

### Summary
- **Target RPS**: 100
- **Actual RPS** (avg of 3 runs): ___
- **Success Rate**: ___% (ideally >99%)
- **Error Count**: ___

### Latency (milliseconds)
- **P50**: ___ms (50th percentile, median)
- **P95**: ___ms (95% of requests faster than this)
- **P99**: ___ms (99% of requests faster than this)
- **Max**: ___ms (slowest observed request)
- **Mean**: ___ms (average)

### Resource Usage
- **CPU Average**: ___%
- **CPU Peak**: ___%
- **Memory Average**: ___MB
- **Memory Peak**: ___MB
- **Open File Descriptors**: ___

### Response Size Validation
- **Violations**: ___% (should be <1%)
- **Issue**: [if any] ___

---

## Profiling Analysis

### Hotspot #1
- **Function**: ___
- **CPU Time**: ___%
- **Location**: `app.py:line_number`
- **Description**: What does it do?

### Hotspot #2
- **Function**: ___
- **CPU Time**: ___%

### Hotspot #3
- **Function**: ___
- **CPU Time**: ___%

### Hotspot #4
- **Function**: ___
- **CPU Time**: ___%

### Hotspot #5
- **Function**: ___
- **CPU Time**: ___%

**Profile Summary**: [Paste relevant output from py-spy flame graph or cProfile]

---

## Bottleneck Identification

### Primary Bottleneck
**What**: ___

**Why**: ___

**Evidence**:
- Profiling shows __% of CPU in [function]
- Reached ___% CPU utilization before hitting RPS target
- [Other evidence]

### Secondary Bottleneck (if any)
**What**: ___

**Why**: ___

### Is Application CPU-bound or I/O-bound?
- [ ] CPU-bound (high CPU%, low I/O wait)
- [ ] I/O-bound (waiting on network/disk)
- [ ] Balanced (mix of both)

---

## Insights & Observations

### What's Working Well
- ___
- ___

### Unexpected Findings
- ___
- ___

### Potential Quick Wins for Next Iteration
1. ___ (estimated impact: __%)
2. ___ (estimated impact: __%)
3. ___ (estimated impact: __%)

---

## Next Iteration (v1) Strategy

Based on bottleneck analysis, planned optimizations:

### Optimization #1: ___
- **Rationale**: Will address [bottleneck] by ___
- **Estimated Impact**: ___x throughput improvement
- **Effort**: [Low / Medium / High]

### Optimization #2: ___
- **Rationale**: ___
- **Estimated Impact**: ___

### Optimization #3: ___
- **Rationale**: ___
- **Estimated Impact**: ___

**Combined Target**: 1k RPS with similar latency percentiles (or improved)

---

## Test Environment Spec

Document for reproducibility:

- **Machine**: ___
- **CPU**: ___ cores @ ___ GHz
- **RAM**: ___ GB
- **Disk**: ___
- **OS**: Windows/Linux (version: ___)
- **Python Version**: ___
- **FastAPI Version**: ___
- **Uvicorn Version**: ___
- **Other Processes Running**: ___

---

## Metrics Files Generated

After load test completes, verify:
- [ ] `metrics_v0.json` (aggregated results)
- [ ] `metrics_v0_run1.json` (run 1 details)
- [ ] `metrics_v0_run2.json` (run 2 details)
- [ ] `metrics_v0_run3.json` (run 3 details)

---

## Reproducibility Checklist

- [ ] Actual RPS from 3 runs within ±5% of each other
- [ ] Latency percentiles stable across runs
- [ ] No application crashes or restarts during tests
- [ ] Load test fully warmed up before measurement window
- [ ] System state consistent (no other heavy processes)

---

## Notes & Comments

[Add any additional observations or issues encountered]

___

**Status**: [Complete when all sections filled and metrics collected]

Next: Document findings in `changes.md` (even though this is v0, write a template for what v0→v1 changed).

