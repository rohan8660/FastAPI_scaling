# Getting Started - Baseline Setup & First Run

This guide walks through setting up and running v0-baseline for the first time.

**Total time**: ~10 minutes setup + 5 minutes run

---

## Prerequisites

- Python 3.9+ installed
- pip available
- Windows PowerShell or bash terminal

---

## Step 1: Install Dependencies (2 min)

From the v0-baseline directory:

```powershell
cd c:\Users\Asus\Desktop\fast_api_scaling\v0-baseline
pip install -r requirements.txt
```

**Expected output**: Packages installed (fastapi, uvicorn, pydantic, aiohttp, psutil)

---

## Step 2: Verify FastAPI App (1 min)

Test the app locally before load testing:

```powershell
python -c "from app import app; print('✓ App imports successfully')"
```

Then inspect endpoints:

```powershell
python -m uvicorn app:app --help
```

---

## Step 3: Start FastAPI Server (1 min)

**Terminal 1**:

```powershell
cd c:\Users\Asus\Desktop\fast_api_scaling\v0-baseline
python -m uvicorn app:app --host 0.0.0.0 --port 8000 --workers 1
```

> Note: if you run from project root (`fast_api_scaling`), use module path:
> `python -m uvicorn v0-baseline.app:app --host 0.0.0.0 --port 8000 --workers 1`

**Expected output**:
```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Application startup complete
```

---

## Step 4: Test Endpoints Manually (1 min)

**Terminal 2** (while server is running):

Test all endpoints to ensure they work:

```powershell
# Health check
curl http://localhost:8000/health

# Data retrieval (try different IDs)
curl http://localhost:8000/api/data/123
curl http://localhost:8000/api/data/999

# Compute endpoint
curl -X POST http://localhost:8000/api/compute `
  -H "Content-Type: application/json" `
  -d '{"numbers": [1, 2, 3], "operation": "fibonacci", "iterations": 25}'

# API docs (in browser)
start http://localhost:8000/docs
```

**Expected**: All endpoints return 200 OK with valid JSON

---

## Step 5: Run Baseline Load Tests (5 min)

**Terminal 3** (new terminal, app still running):

```powershell
cd c:\Users\Asus\Desktop\fast_api_scaling\v0-baseline
python ../shared/load_test.py `
  --target-rps 100 `
  --duration 60 `
  --warmup 30 `
  --runs 3 `
  --version v0 `
  --output-dir .
```

**What happens**:
- **Run 1/3**: Warmup 30s, then measure for 60s → saves `metrics_v0_run1.json`
- **Run 2/3**: Waits 10s, repeats → saves `metrics_v0_run2.json`
- **Run 3/3**: Waits 10s, repeats → saves `metrics_v0_run3.json`
- **Final**: Aggregates all 3 → saves `metrics_v0.json`

**Total time**: ~5 minutes (3 runs × ~90 seconds each + gaps)

**Expected output**:
```
============================================================
FastAPI Scaling Load Test
============================================================
Target RPS: 100
...
[RUN 1 SUMMARY]
  Actual RPS: 99.5
  P50 Latency: 5.3ms
  P99 Latency: 28.9ms
  Error Rate: 0.02%
  CPU Avg: 45.8%
  Memory Peak: 158.1MB

✓ Saved aggregated metrics to metrics_v0.json
```

---

## Step 6: Review Baseline Results (1 min)

Check the generated metrics:

```powershell
# View summary
Get-Content metrics_v0.json | ConvertFrom-Json | ConvertTo-Json

# Or open in editor
code metrics_v0.json
```

**Key metrics to note**:
- `summary.actual_rps`: Did we hit 100 RPS?
- `latency_ms.p99`: P99 latency (should be <30ms)
- `resources.cpu_avg_percent`: CPU usage
- `resources.memory_peak_mb`: Peak memory

---

## Step 7: Profile the Baseline (Optional, ~1 min)

If `py-spy` is installed, capture a profile:

```powershell
py-spy record --function -d 30 -o profile_v0.svg -- `
  python -m uvicorn app:app --workers 1
```

Then open `profile_v0.svg` in browser to see flame graph of hotspots.

If `py-spy` not installed:

```powershell
pip install py-spy
```

---

## Step 8: Document Findings (5 min)

Edit `v0-baseline/ITERATION_LOG.md`:

1. Fill in "Baseline Metrics" section with values from `metrics_v0.json`
2. Run profiling and fill "Profiling Analysis" section
3. Identify primary bottleneck

**Questions to answer**:
- What function consumed most CPU time?
- Did we reach 100 RPS target?
- Is system CPU-bound or I/O-bound?
- What would be the #1 priority to optimize for v1?

---

## Troubleshooting

### Connection Refused
**Problem**: `curl` fails with "Failed to connect"

**Solution**: Ensure server started in Terminal 1. Check for port conflicts:
```powershell
netstat -ano | findstr :8000
```

### Load Test Times Out
**Problem**: Load test hangs or times out

**Solution**: 
1. Check server is responding: `curl http://localhost:8000/health`
2. Monitor server logs for errors
3. Reduce `--target-rps` to 50 for initial test

### High Error Rate (>1%)
**Problem**: Metrics show many failed requests

**Solution**:
1. Check server logs for exceptions
2. Verify app is not crashing or restarting
3. Check system resources (CPU, memory)

### py-spy Install Fails
**Problem**: `pip install py-spy` fails

**Solution**: Requires build tools on Windows. Alternative profiling:
```powershell
python -m cProfile -s cumtime -m uvicorn app:app | head -20
```

---

## What's Next?

After baseline is complete:

1. ✓ Review findings in `ITERATION_LOG.md`
2. ✓ Identify #1 optimization for v1-1k
3. → Move to v1-1k when ready (implement optimizations, test at 1k RPS)
4. → Repeat for v2, v3, v4

---

## File Summary (After First Run)

Expected files after completing all steps:

```
v0-baseline/
├── app.py                      ✓ (already created)
├── requirements.txt            ✓ (already created)
├── ITERATION_LOG.md            ✓ (fill with results)
├── changes.md                  ✓ (baseline notes)
├── metrics_v0.json             ← Generated by load test
├── metrics_v0_run1.json        ← Generated by load test
├── metrics_v0_run2.json        ← Generated by load test
├── metrics_v0_run3.json        ← Generated by load test
└── profile_v0.svg              ← (if py-spy profiling done)
```

---

## Success Criteria

Baseline is complete when:

- [ ] App starts without errors
- [ ] All 4 endpoints respond correctly (test manually)
- [ ] Load test completes 3 runs successfully
- [ ] `metrics_v0.json` generated with valid data
- [ ] Actual RPS ≥ 90 (acceptable variance)
- [ ] P99 latency <100ms
- [ ] Primary bottleneck identified in ITERATION_LOG.md

**Once complete**: Ready to optimize for v1-1k! 🚀

