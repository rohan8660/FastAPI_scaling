#!/usr/bin/env python3
"""
FastAPI Scaling Project - Load Test Harness

This module implements the load testing framework for measuring FastAPI application performance
across different optimization iterations. It collects per-request metrics and aggregates them
into JSON reports for comparison.

Usage:
    python load_test.py --target-rps 100 --duration 60 --runs 3 --output-dir .

"""

import argparse
import asyncio
import json
import os
import shutil
import statistics
import sys
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Tuple

import aiohttp
import psutil


@dataclass
class RequestMetric:
    """Single request measurement"""

    timestamp_ms: float
    endpoint: str
    method: str
    request_size: int
    response_size: int
    status_code: int
    response_time_ms: float
    error: str = None


class LoadTestRunner:
    """Main load test execution and metrics collection"""

    def __init__(
        self,
        base_url: str = "http://localhost:8000",
        target_rps: int = 100,
        warmup_seconds: int = 10,
        duration_seconds: int = 60,
        cooldown_seconds: int = 10,
    ):
        self.base_url = base_url.rstrip("/")
        self.target_rps = target_rps
        self.warmup_seconds = warmup_seconds
        self.duration_seconds = duration_seconds
        self.cooldown_seconds = cooldown_seconds
        self.metrics: List[RequestMetric] = []
        self.system_metrics: List[Dict[str, Any]] = []

    async def make_request(
        self,
        session: aiohttp.ClientSession,
        endpoint: str,
        method: str = "GET",
        data=None,
    ) -> RequestMetric:
        """Execute single HTTP request and record metric"""
        url = f"{self.base_url}{endpoint}"
        start_time = time.perf_counter() * 1000

        try:
            async with session.request(
                method,
                url,
                json=data,
                timeout=aiohttp.ClientTimeout(total=30),
            ) as resp:
                response_data = await resp.text()
                end_time = time.perf_counter() * 1000

                response_time_ms = end_time - start_time
                return RequestMetric(
                    timestamp_ms=start_time,
                    endpoint=endpoint,
                    method=method,
                    request_size=len(json.dumps(data)) if data else 0,
                    response_size=len(response_data.encode("utf-8")),
                    status_code=resp.status,
                    response_time_ms=response_time_ms,
                    error=None if resp.status == 200 else f"HTTP {resp.status}",
                )
        except asyncio.TimeoutError:
            end_time = time.perf_counter() * 1000
            return RequestMetric(
                timestamp_ms=start_time,
                endpoint=endpoint,
                method=method,
                request_size=len(json.dumps(data)) if data else 0,
                response_size=0,
                status_code=0,
                response_time_ms=end_time - start_time,
                error="Timeout",
            )
        except Exception as e:
            end_time = time.perf_counter() * 1000
            return RequestMetric(
                timestamp_ms=start_time,
                endpoint=endpoint,
                method=method,
                request_size=len(json.dumps(data)) if data else 0,
                response_size=0,
                status_code=0,
                response_time_ms=end_time - start_time,
                error=str(e),
            )

    def get_endpoint_and_data(self, request_number: int) -> Tuple[str, str, Dict]:
        """
        Determine endpoint based on load distribution.
        70% GET /api/data/{id}
        20% POST /api/compute
        5% GET /health
        5% GET /api/db-lookup/{id}
        """
        import random

        rand = random.randint(1, 100)
        request_id = request_number % 1000  # Cycle through 0-999

        if rand <= 70:
            endpoint = f"/api/data/{request_id}"
            return endpoint, "GET", None
        elif rand <= 90:
            compute_data = {
                "numbers": [1, 2, 3, 4, 5, 10, 15, 20],
                "operation": "fibonacci",
                "iterations": 25,
            }
            return "/api/compute", "POST", compute_data
        elif rand <= 95:
            return "/health", "GET", None
        else:
            endpoint = f"/api/db-lookup/{request_id}"
            return endpoint, "GET", None

    async def load_generator(self, session: aiohttp.ClientSession, target_rps: float):
        """Generate requests at target RPS"""
        request_count = 0
        start_time = time.time()
        interval = 1.0 / target_rps  # Time between requests

        while True:
            current_time = time.time()
            elapsed = current_time - start_time

            # Calculate how many requests should have been sent by now
            expected_count = elapsed * target_rps
            # Only send if we're behind schedule
            if request_count < expected_count:
                endpoint, method, data = self.get_endpoint_and_data(request_count)
                task = asyncio.create_task(
                    self.make_request(session, endpoint, method, data)
                )
                self.metrics.append(task)
                request_count += 1
                yield
            else:
                await asyncio.sleep(
                    interval * 0.1
                )  # Small sleep to prevent busy waiting
                yield

    async def monitor_system(self):
        """Periodically collect system resource metrics"""
        process = psutil.Process(os.getpid())
        while True:
            try:
                cpu_percent = process.cpu_percent(interval=0.1)
                memory_info = process.memory_info()
                open_fds = len(process.open_files())

                self.system_metrics.append(
                    {
                        "timestamp_ms": time.time() * 1000,
                        "cpu_percent": cpu_percent,
                        "memory_mb": memory_info.rss / (1024 * 1024),
                        "open_fds": open_fds,
                    }
                )
                await asyncio.sleep(1)
            except Exception as e:
                print(f"Warning: Failed to collect system metrics: {e}")
                await asyncio.sleep(1)

    async def run_test(self) -> Dict[str, Any]:
        """Execute full load test (warmup + measurement + cooldown)"""
        print(f"\n{'=' * 60}")
        print("FastAPI Scaling Load Test")
        print(f"{'=' * 60}")
        print(f"Target RPS: {self.target_rps}")
        print(
            f"Warmup: {self.warmup_seconds}s | Measurement: {self.duration_seconds}s | Cooldown: {self.cooldown_seconds}s"
        )
        print(f"URL: {self.base_url}")
        print(f"{'=' * 60}\n")

        connector = aiohttp.TCPConnector(limit=256, limit_per_host=256)
        timeout = aiohttp.ClientTimeout(total=None)

        async with aiohttp.ClientSession(
            connector=connector, timeout=timeout
        ) as session:
            # Start system monitoring
            monitor_task = asyncio.create_task(self.monitor_system())

            # Phase 1: Warmup (ramping load)
            print(
                f"[WARMUP] Ramping {self.target_rps} RPS over {self.warmup_seconds}s..."
            )
            warmup_rps = self.target_rps / self.warmup_seconds
            self.metrics = []

            # warmup_tasks = []
            async for _ in self.load_generator(session, warmup_rps):
                if len(self.metrics) * (1 / warmup_rps) > self.warmup_seconds:
                    break
                await asyncio.sleep(0.001)

            # Wait for warmup requests to complete
            await asyncio.gather(*self.metrics, return_exceptions=True)
            self.metrics = []
            print("[WARMUP] Complete. Discarding warmup data.")

            # Wait before measurement phase
            await asyncio.sleep(2)

            # Phase 2: Measurement (steady state)
            print(
                f"[MEASUREMENT] Maintaining {self.target_rps} RPS for {self.duration_seconds}s..."
            )
            measurement_start = time.time()
            measurement_metrics = []

            async for _ in self.load_generator(session, self.target_rps):
                elapsed = time.time() - measurement_start
                if elapsed > self.duration_seconds:
                    break
                await asyncio.sleep(0.001)

            # Wait for all in-flight requests to complete during measurement
            print("[MEASUREMENT] Duration complete. Waiting for in-flight requests...")
            measurement_results = await asyncio.gather(
                *self.metrics, return_exceptions=True
            )
            measurement_metrics = [
                m for m in measurement_results if isinstance(m, RequestMetric)
            ]
            self.metrics = []
            print(f"[MEASUREMENT] Got {len(measurement_metrics)} completed requests.")

            # Phase 3: Cooldown (wait for final requests)
            print(f"[COOLDOWN] Waiting {self.cooldown_seconds}s for final requests...")
            await asyncio.sleep(self.cooldown_seconds)
            print("[COOLDOWN] Complete.")

            # Stop monitoring
            monitor_task.cancel()

            # Process results
            return self.compute_metrics(measurement_metrics)

    def compute_metrics(self, metrics: List[RequestMetric]) -> Dict[str, Any]:
        """Aggregate raw metrics into summary statistics"""
        if not metrics:
            print("ERROR: No metrics collected!")
            return {}

        # Separate successful and failed requests
        successful = [m for m in metrics if m.status_code == 200]
        failed = [m for m in metrics if m.status_code != 200 or m.error]

        # Duration from first to last request
        first_timestamp = min(m.timestamp_ms for m in metrics)
        last_timestamp = max(m.timestamp_ms for m in metrics)
        duration_seconds = (last_timestamp - first_timestamp) / 1000

        # Response times (milliseconds)
        response_times = [m.response_time_ms for m in successful]
        response_times_sorted = sorted(response_times)

        # Helper to compute percentile
        def percentile(data: List[float], p: float) -> float:
            if not data:
                return 0
            index = int((p / 100) * len(data))
            return data[min(index, len(data) - 1)]

        # System metrics
        cpu_values = [m.get("cpu_percent", 0) for m in self.system_metrics]
        memory_values = [m.get("memory_mb", 0) for m in self.system_metrics]

        # Response size validation
        expected_size = {
            "/health": 50,
            "/api/data": 1000,
            "/api/compute": 800,
            "/api/db-lookup": 500,
        }
        size_violations = 0
        for m in successful:
            endpoint_key = "/".join(m.endpoint.split("/")[:3])  # Normalize endpoint
            target = expected_size.get(endpoint_key, 0)
            if target > 0 and abs(m.response_size - target) / target > 0.05:
                size_violations += 1

        # Group by endpoint
        endpoint_stats = {}
        for endpoint in ["/health", "/api/data", "/api/compute", "/api/db-lookup"]:
            endpoint_metrics = [m for m in successful if endpoint in m.endpoint]
            if endpoint_metrics:
                endpoint_times = [m.response_time_ms for m in endpoint_metrics]
                endpoint_stats[endpoint] = {
                    "count": len(endpoint_metrics),
                    "latency_p50_ms": percentile(sorted(endpoint_times), 50),
                    "latency_p99_ms": percentile(sorted(endpoint_times), 99),
                    "error_count": sum(
                        1 for m in metrics if endpoint in m.endpoint and m.error
                    ),
                }

        result = {
            "metadata": {
                "version": "load-test-v1",
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "target_rps": self.target_rps,
                "duration_seconds": self.duration_seconds,
                "warmup_seconds": self.warmup_seconds,
            },
            "summary": {
                "successful_requests": len(successful),
                "failed_requests": len(failed),
                "error_rate_percent": (len(failed) / len(metrics) * 100)
                if metrics
                else 0,
                "actual_rps": len(successful) / duration_seconds
                if duration_seconds > 0
                else 0,
            },
            "latency_ms": {
                "min": min(response_times) if response_times else 0,
                "p50": percentile(response_times_sorted, 50),
                "p95": percentile(response_times_sorted, 95),
                "p99": percentile(response_times_sorted, 99),
                "max": max(response_times) if response_times else 0,
                "mean": statistics.mean(response_times) if response_times else 0,
                "stddev": statistics.stdev(response_times)
                if len(response_times) > 1
                else 0,
            },
            "resources": {
                "cpu_avg_percent": statistics.mean(cpu_values) if cpu_values else 0,
                "cpu_peak_percent": max(cpu_values) if cpu_values else 0,
                "memory_avg_mb": statistics.mean(memory_values) if memory_values else 0,
                "memory_peak_mb": max(memory_values) if memory_values else 0,
            },
            "response_sizes": {
                "avg_bytes": statistics.mean([m.response_size for m in successful])
                if successful
                else 0,
                "violations_count": size_violations,
                "violations_percent": (size_violations / len(successful) * 100)
                if successful
                else 0,
            },
            "endpoint_breakdown": endpoint_stats,
        }

        return result


async def main():
    parser = argparse.ArgumentParser(
        description="FastAPI Scaling Project - Load Test Harness"
    )
    parser.add_argument(
        "--target-rps", type=int, default=100, help="Target requests per second"
    )
    parser.add_argument(
        "--duration", type=int, default=60, help="Measurement window duration (seconds)"
    )
    parser.add_argument(
        "--warmup", type=int, default=30, help="Warmup duration (seconds)"
    )
    parser.add_argument("--runs", type=int, default=3, help="Number of runs to execute")
    parser.add_argument(
        "--output-dir", type=str, default=".", help="Output directory for metrics"
    )
    parser.add_argument(
        "--url", type=str, default="http://localhost:8000", help="FastAPI base URL"
    )
    parser.add_argument(
        "--version", type=str, default="v0", help="Version tag for output files"
    )

    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)

    all_results = []

    for run_num in range(1, args.runs + 1):
        print(f"\n\n{'#' * 60}")
        print(f"# RUN {run_num}/{args.runs}")
        print(f"{'#' * 60}")

        runner = LoadTestRunner(
            base_url=args.url,
            target_rps=args.target_rps,
            duration_seconds=args.duration,
        )

        result = await runner.run_test()
        all_results.append(result)

        # Save per-run metrics
        run_file = os.path.join(
            args.output_dir, f"metrics_{args.version}_run{run_num}.json"
        )
        with open(run_file, "w") as f:
            json.dump(result, f, indent=2)
        print(f"\n✓ Saved run {run_num} metrics to {run_file}")

        # Print summary
        print(f"\n[RUN {run_num} SUMMARY]")
        print(f"  Actual RPS: {result['summary']['actual_rps']:.1f}")
        print(f"  P50 Latency: {result['latency_ms']['p50']:.2f}ms")
        print(f"  P99 Latency: {result['latency_ms']['p99']:.2f}ms")
        print(f"  Error Rate: {result['summary']['error_rate_percent']:.2f}%")
        print(f"  CPU Avg: {result['resources']['cpu_avg_percent']:.1f}%")
        print(f"  Memory Peak: {result['resources']['memory_peak_mb']:.1f}MB")

        if run_num < args.runs:
            print("\n⏳ Waiting 10s before next run...")
            await asyncio.sleep(10)

    # Aggregate results
    print(f"\n\n{'=' * 60}")
    print("AGGREGATED RESULTS")
    print(f"{'=' * 60}")

    aggregated = {
        "metadata": {
            "version": args.version,
            "runs": args.runs,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "target_rps": args.target_rps,
        },
        "summary": {
            "successful_requests_total": sum(
                r["summary"]["successful_requests"] for r in all_results
            ),
            "failed_requests_total": sum(
                r["summary"]["failed_requests"] for r in all_results
            ),
            "error_rate_percent": statistics.mean(
                [r["summary"]["error_rate_percent"] for r in all_results]
            ),
            "actual_rps_avg": statistics.mean(
                [r["summary"]["actual_rps"] for r in all_results]
            ),
        },
        "latency_ms": {
            "p50": statistics.mean([r["latency_ms"]["p50"] for r in all_results]),
            "p95": statistics.mean([r["latency_ms"]["p95"] for r in all_results]),
            "p99": statistics.mean([r["latency_ms"]["p99"] for r in all_results]),
            "max": max([r["latency_ms"]["max"] for r in all_results]),
            "mean": statistics.mean([r["latency_ms"]["mean"] for r in all_results]),
        },
        "resources": {
            "cpu_avg_percent": statistics.mean(
                [r["resources"]["cpu_avg_percent"] for r in all_results]
            ),
            "cpu_peak_percent": max(
                [r["resources"]["cpu_peak_percent"] for r in all_results]
            ),
            "memory_avg_mb": statistics.mean(
                [r["resources"]["memory_avg_mb"] for r in all_results]
            ),
            "memory_peak_mb": max(
                [r["resources"]["memory_peak_mb"] for r in all_results]
            ),
        },
        "runs": [
            {
                "run_number": i + 1,
                "rps": r["summary"]["actual_rps"],
                "p50_ms": r["latency_ms"]["p50"],
                "p99_ms": r["latency_ms"]["p99"],
                "error_rate_percent": r["summary"]["error_rate_percent"],
            }
            for i, r in enumerate(all_results)
        ],
    }

    agg_file = os.path.join(args.output_dir, f"metrics_{args.version}.json")
    
    # Remove directory if it exists (can happen from previous runs)
    if os.path.isdir(agg_file):
        shutil.rmtree(agg_file)
    
    with open(agg_file, "w") as f:
        json.dump(aggregated, f, indent=2)
    print(f"\n✓ Saved aggregated metrics to {agg_file}")

    print("\n[FINAL SUMMARY]")
    print(f"  Target RPS: {args.target_rps}")
    print(f"  Actual RPS (avg): {aggregated['summary']['actual_rps_avg']:.1f}")
    print(f"  P50 Latency: {aggregated['latency_ms']['p50']:.2f}ms")
    print(f"  P99 Latency: {aggregated['latency_ms']['p99']:.2f}ms")
    print(f"  Error Rate: {aggregated['summary']['error_rate_percent']:.2f}%")
    print(f"  CPU Avg: {aggregated['resources']['cpu_avg_percent']:.1f}%")
    print(f"  Memory Peak: {aggregated['resources']['memory_peak_mb']:.1f}MB")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n[INTERRUPTED] Load test cancelled by user.")
        sys.exit(0)
