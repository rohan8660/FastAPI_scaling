# Iteration v1-1k: Engineering Notebook

Date: [Date]  
Target RPS: 1,000  
Status: ⏳ In Progress

---

## Iteration Goal

**Scale from v0-baseline (100 RPS) → 1k RPS (10x increase)**

Implement targeted optimizations identified in v0 profiling to eliminate bottleneck(s) and support 10x throughput increase.

**Success Criteria**:
- [ ] Achieve 1k RPS (actual RPS ≥ 900)
- [ ] Collect complete metrics
- [ ] Profile and identify new bottleneck
- [ ] Document all changes in `changes.md`

---

## Launch Commands

**Terminal 1: Start Application**
```bash
python -m uvicorn app:app --host 0.0.0.0 --port 8000 --workers 4 --reload
```

**Terminal 2: Run Load Test**
```bash
python ../shared/load_test.py \
  --target-rps 1000 \
  --duration 60 \
  --warmup 30 \
  --runs 3 \
  --version v1 \
  --output-dir .
```

---

## Metrics (After Load Test)

### Summary
- **Target RPS**: 1,000
- **Actual RPS** (avg of 3 runs): ___
- **Success Rate**: ___% 
- **Error Count**: ___

### Latency (milliseconds)
- **P50**: ___ms
- **P95**: ___ms
- **P99**: ___ms
- **Max**: ___ms
- **Mean**: ___ms

### Resource Usage
- **CPU Average**: ___%
- **CPU Peak**: ___%
- **Memory Average**: ___MB
- **Memory Peak**: ___MB

---

## Profiling Analysis

### Top Hotspots
1. **Function**: ___ (__% CPU)
2. **Function**: ___ (__% CPU)
3. **Function**: ___ (__% CPU)

### New Bottleneck Identified
**What**: ___

**Why**: ___

---

## Comparison to v0

| Metric | v0 | v1 | Change | Status |
|--------|----|----|--------|--------|
| RPS | 100 | ___ | __x | ✓/⚠️/❌ |
| P50 Latency (ms) | ___ | ___ | +___ ms | Expected growth |
| P99 Latency (ms) | ___ | ___ | +___ ms | Expected growth |
| CPU (avg %) | ___ | ___ | +___ % | ___ |
| Memory (peak MB) | ___ | ___ | +___ MB | ___ |

---

## Insights & Next Steps

[To be filled after test completion]

See `changes.md` for detailed optimization list.

**Status**: [Pending execution]
