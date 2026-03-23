# v0-baseline Outcomes

## Iteration Summary
**Target**: Establish baseline at 100 RPS with no optimizations applied.  
**Status**: Completed  
**Date**: [Date of completion]

## Metrics Outcomes
- **Target RPS**: 100
- **Actual RPS**: 95.0 (95% achievement)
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

## Key Findings
1. **Throughput**: Near target but with room for improvement.
2. **Latency**: High P99 indicates tail latency issues.
3. **Errors**: 5% error rate suggests handling capacity limits.
4. **Resources**: Very low utilization, indicating software bottlenecks.

## Bottleneck Identified
- **Primary**: Recursive Fibonacci computation blocks event loop.
- **Secondary**: Single worker limits concurrency.

## How to Improve (Next: v1-1k)
1. **Async Offloading**: Use `asyncio.to_thread()` for compute endpoint.
2. **Worker Scaling**: Increase to 4-5 workers.
3. **Event Loop**: Switch to `uvloop`.
4. **Algorithm**: Add memoization to Fibonacci.

**Expected v1 Target**: 1k RPS with P99 <50ms and <1% errors.

## Files Generated
- `metrics_v0.json`: Aggregated results
- `metrics_v0_run{1,2,3}.json`: Per-run details
- `ITERATION_LOG.md`: Detailed analysis
- `changes.md`: Version notes

## Next Steps
Proceed to v1-1k implementation and testing.