# Testing Methodology & Metrics Collection

This document defines the load testing approach, metrics collection strategy, and how to ensure reproducible benchmarking across all scaling iterations.

---

## Load Test Strategy

### Objective
Generate controlled HTTP load against FastAPI endpoints at increasing target RPS levels (100 → 1k → 10k → 100k → 1M) and measure system behavior (throughput, latency, resource usage).

### Test Phases

#### Phase 1: Warmup (30 seconds)
- Gradually ramp requests from 0 to target RPS
- Purpose: Allow JIT compilation, connection pooling setup, cache initialization
- Metric collection: **NOT included** in final results (discarded)
- Ramp formula: Linear increase over 30 seconds

#### Phase 2: Measurement Window (60-120 seconds at target RPS)
- Maintain steady target RPS
- Purpose: Collect stable metrics at steady state
- Metric collection: **ALL metrics collected** during this window
- Duration: 60 seconds (minimum), can extend to 120 seconds for better statistics

#### Phase 3: Cooldown (10 seconds)
- Stop sending requests
- Purpose: Capture tail latencies and allow system to stabilize
- Metric collection: Finish any in-flight requests, measure final metrics

### Test Execution Parameters

| Parameter | Value | Notes |
|-----------|-------|-------|
| Warmup Duration | 30s | Linear ramp to target RPS |
| Measurement Window | 60-120s | Steady state |
| Cooldown | 10s | Finish in-flight |
| Target RPS Increments | 100, 1k, 10k, 100k, 1M | One per iteration |
| Runs Per Iteration | 3 | Average all runs |
| Test Timeout | 300s total | Warmup + measurement + cooldown |

### Load Distribution

**Endpoint mix** (execute in random order):
- 70% `GET /api/data/{id}` with `id` uniformly random [0, 999]
- 20% `POST /api/compute` with fixed request body
- 5% `GET /health`
- 5% `GET /api/db-lookup/{id}` (if DB endpoint enabled, else shift to /api/data)

**Justification**: Mix is realistic (read-heavy, occasional compute, health checks)

---

## Metrics Collection

### Per-Request Metrics

For each individual request, record:

1. **Timestamp** (milliseconds): When request started
2. **Endpoint**: Which endpoint was called
3. **Request Size** (bytes): HTTP request body size
4. **Response Size** (bytes): HTTP response body size
5. **Status Code**: HTTP status (200, 500, etc.)
6. **Response Time** (milliseconds): Wall-clock time from request send to response received
7. **Error**: None, or error message if failed

### Aggregated Metrics (computed post-test)

Compute these statistics across all requests in the measurement window:

#### Throughput
- **RPS** (Requests/second): Total requests / total seconds
- **Total Requests**: Count of successfully completed requests
- **Errors**: Count of failed requests (status != 200)
- **Error Rate**: errors / total_requests * 100%

#### Latency (Response Time in milliseconds)
- **Min**: Fastest response
- **P50** (Median): 50th percentile
- **P95**: 95th percentile (95% of requests faster than this)
- **P99**: 99th percentile
- **Max**: Slowest response
- **Mean**: Average response time
- **StdDev**: Standard deviation

**Why percentiles**: p50 hides tail latency; p95/p99 show SLA-critical slow responses

#### Resource Usage

Collect system-wide metrics every 1 second during measurement window:

- **CPU Usage** (%): `(CPU count used / total CPU count) * 100`, average across window
- **Memory Usage** (MB): Peak RSS memory during test, and average
- **Network I/O** (bytes/sec): Inbound + outbound bytes per second (via system monitoring)
- **Open File Descriptors**: Peak count (to detect FD exhaustion)

**Collection Method**:
- On Windows: Use `psutil` library or Performance Monitor
- On Linux: Use `/proc/stat`, `/proc/self/status` or `psutil`
- Tool: Custom Python monitoring in load test harness

#### Response Size Validation

- **Average Response Size** (bytes): Mean across all responses
- **Size Violations**: Count of responses outside ±5% target
- **Note**: Flag warnings if violations exceed 1% of requests

---

## Metrics Output Format

### Per-Run JSON Output: `metrics_v{X}_run{N}.json`

Save detailed metrics from each individual test run:

```json
{
  "metadata": {
    "version": "v0-baseline",
    "run_number": 1,
    "timestamp": "2025-01-15T10:30:00Z",
    "target_rps": 100,
    "duration_seconds": 60,
    "warmup_seconds": 30
  },
  "summary": {
    "successful_requests": 6000,
    "failed_requests": 2,
    "error_rate_percent": 0.033,
    "actual_rps": 99.8
  },
  "latency_ms": {
    "min": 0.5,
    "p50": 5.2,
    "p95": 15.8,
    "p99": 28.4,
    "max": 112.3,
    "mean": 6.1,
    "stddev": 8.5
  },
  "resources": {
    "cpu_avg_percent": 45.2,
    "cpu_peak_percent": 62.1,
    "memory_avg_mb": 128.5,
    "memory_peak_mb": 156.3,
    "open_fds_peak": 1024
  },
  "endpoint_breakdown": {
    "GET_/api/data/{id}": {
      "count": 4200,
      "latency_p50_ms": 3.1,
      "latency_p99_ms": 12.5,
      "error_count": 0
    },
    "POST_/api/compute": {
      "count": 1200,
      "latency_p50_ms": 12.5,
      "latency_p99_ms": 25.3,
      "error_count": 1
    },
    "GET_/health": {
      "count": 300,
      "latency_p50_ms": 0.8,
      "latency_p99_ms": 2.1,
      "error_count": 0
    },
    "GET_/api/db-lookup/{id}": {
      "count": 300,
      "latency_p50_ms": 8.5,
      "latency_p99_ms": 18.9,
      "error_count": 1
    }
  },
  "response_sizes": {
    "avg_bytes": 987,
    "violations_count": 0,
    "violations_percent": 0
  },
  "percentiles_raw": {
    "p1": 1.2,
    "p5": 2.3,
    "p10": 3.1,
    "p25": 4.5,
    "p50": 5.2,
    "p75": 7.8,
    "p90": 14.2,
    "p95": 15.8,
    "p99": 28.4,
    "p99.9": 95.6
  }
}
```

### Aggregated Results: `metrics_v{X}.json`

After running 3 runs, aggregate into final metrics file:

```json
{
  "metadata": {
    "version": "v0-baseline",
    "runs": 3,
    "timestamp": "2025-01-15T10:30:00Z",
    "target_rps": 100
  },
  "summary": {
    "successful_requests_total": 18000,
    "failed_requests_total": 4,
    "error_rate_percent": 0.022,
    "actual_rps_avg": 99.5
  },
  "latency_ms": {
    "p50": 5.3,
    "p95": 16.1,
    "p99": 28.9,
    "max": 115.2,
    "mean": 6.0,
    "stddev": 8.4,
    "note": "aggregated across 3 runs"
  },
  "resources": {
    "cpu_avg_percent": 45.8,
    "cpu_peak_percent": 62.5,
    "memory_avg_mb": 130.2,
    "memory_peak_mb": 158.1
  },
  "runs": [
    {
      "run_number": 1,
      "rps": 99.8,
      "p50_ms": 5.2,
      "p99_ms": 28.4,
      "error_rate_percent": 0.033
    },
    {
      "run_number": 2,
      "rps": 99.6,
      "p50_ms": 5.4,
      "p99_ms": 29.1,
      "error_rate_percent": 0.017
    },
    {
      "run_number": 3,
      "rps": 99.1,
      "p50_ms": 5.3,
      "p99_ms": 29.2,
      "error_rate_percent": 0.022
    }
  ]
}
```

---

## Profiling Strategy

### Profiling Purpose
Identify hotspots (functions consuming most CPU time) to guide optimization decisions.

### Tools

**Primary**: `py-spy` (statistical sampling profiler)
```bash
py-spy record --function -d 30 -o profile.svg -- python -m uvicorn app:app --workers 1
```

**Alternative**: `cProfile` (deterministic, but has overhead)
```bash
python -m cProfile -s cumtime app.py | head -30
```

### Profiling Execution

1. **Separate from load test**: Profile in a low-load baseline run (e.g., 10 RPS constant), not during peak load
2. **Duration**: 30-60 seconds
3. **Sampling rate**: Default 100 Hz (low overhead, statistically sound)
4. **Output format**: Flame graph (SVG) via py-spy, or text table via cProfile

### Profiling Analysis

**What to look for**:
- Top 5 functions by `% of total CPU time`
- Any functions with >10% time allocation
- Unexpected hotspots (e.g., serialization, JSON parsing)
- GIL contention indicators (asyncio.run, threading overhead)

**Recording in ITERATION_LOG.md**:
- List top 5 functions with % CPU each
- Identify bottleneck (e.g., "40% in Fibonacci recursion", "25% in JSON serialization")
- Propose fix for next iteration

### Profiling Reproducibility

- Profile same endpoint distribution as load test
- Use deterministic load (constant RPS, not ramping)
- Run 2x and compare; should be similar (>80% same hotspots)

---

## Reproducibility & Validation

### Load Test Reproducibility

**Expected variance**: ±5% across runs

**Reasons for variance**:
- OS scheduling variation
- Network jitter (if using remote target)
- Cache state changes
- Garbage collection timing

**Validation check**: Run same test 2x immediately after each other; if results diverge >10%, investigate:
- Was test properly warmed up?
- Did system state change (other processes running)?
- Did application crash or restart?

### Metrics Validation Checklist

Before considering metrics valid:

- [ ] All 3 runs completed without errors
- [ ] Actual RPS ±5% of target RPS (e.g., target 100, actual 95-105)
- [ ] Latency p99 > p95 > p50 (monotonic increasing)
- [ ] Max latency > p99 (always true, sanity check)
- [ ] Error rate < 1% (alert if higher)
- [ ] Response sizes within ±5% of spec (flag violations)
- [ ] CPU and memory usage reasonable (not maxed out unless expected)

---

## Test Environment Specifications

Document these for each test run (important for reproducibility):

- **Machine**: CPU model, # cores, RAM GB, disk type
- **OS**: Windows/Linux version
- **Python Version**: 3.9, 3.10, 3.11, etc.
- **FastAPI Version**: Used in requirements.txt
- **Uvicorn Version**: Worker configuration
- **Network**: If remote, latency/bandwidth; if local, localhost
- **Other Processes**: Kill background apps; note if any running

---

## Load Test Harness (Python Implementation)

The load test harness (`shared/load_test.py`) will:

1. **Accept command-line arguments**:
   - `--target-rps` (int): Target RPS to achieve
   - `--duration` (int): Measurement window in seconds (default 60)
   - `--warmup` (int): Warmup duration in seconds (default 30)
   - `--runs` (int): Number of runs to execute (default 3)
   - `--output-dir` (str): Where to save metrics JSON files
   - `--url` (str): Base URL of FastAPI app (default `http://localhost:8000`)

2. **Execute load test phases**:
   - Warmup with linear ramp
   - Measurement window at steady RPS
   - Cooldown

3. **Collect Per-request metrics** (timestamp, endpoint, response time, status, size)

4. **Aggregate metrics** at end of test

5. **Save outputs**:
   - Per-run JSON: `metrics_v{X}_run{N}.json`
   - Aggregated JSON: `metrics_v{X}.json`
   - Text summary: `metrics_v{X}_summary.txt`

---

## Comparison Across Iterations

### Cross-Version Metrics Table

In `shared/comparison_report.md`, create table:

| Version | Target RPS | Actual RPS | P50 (ms) | P99 (ms) | CPU (%) | Memory (MB) | Status |
|---------|-----------|-----------|----------|----------|---------|------------|--------|
| v0-baseline | 100 | 99.5 | 5.3 | 28.9 | 45.8 | 130.2 | ✓ |
| v1-1k | 1000 | 980 | 8.2 | 45.1 | 62.1 | 185.5 | ✓ |
| v2-10k | 10000 | 9500 | 12.5 | 89.3 | 85.3 | 256.7 | ⚠️ CPU high |
| v3-100k | 100000 | ??? | ??? | ??? | ??? | ??? | (pending) |
| v4-1m | 1000000 | ??? | ??? | ??? | ??? | ??? | (pending) |

### Efficiency Metrics

Calculate for trend analysis:

- **Latency per 10x RPS increase**: How much does p50 grow?
- **CPU efficiency**: RPS per % CPU (higher = better)
- **Memory efficiency**: RPS per MB (higher = better)
- **Scaling curve**: Is latency O(n), O(n log n), O(n²)? (ideally O(1) or O(log n))

---

## Notes for Test Runners

1. **Run from `v{N}-*/` directory** where app.py exists
2. **Start app first**: `python -m uvicorn app:app --host 0.0.0.0 --port 8000 --workers 1` (v0)
3. **Run load test** from that same directory: `python ../shared/load_test.py --target-rps 100 --output-dir .`
4. **Wait for completion**: ~3-5 minutes total for all 3 runs + cooldown
5. **Check outputs**: `metrics_v0.json` should be created with aggregated results
6. **Review for errors**: If any run failed, check app logs and re-run

