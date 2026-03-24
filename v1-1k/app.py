"""
Fast API Scaling Project - v1: 1k RPS Optimization

Optimized FastAPI application for 1k RPS target.
Endpoints:
1. GET /health - Minimal health check
2. GET /api/data/{id} - Simple in-memory lookup (fixed ~1KB response)
3. POST /api/compute - CPU-intensive compute with async threading (fixed ~800B response)

Optimizations:
- Iterative Fibonacci instead of recursive (faster computation)
- Async threading for CPU-bound compute to avoid blocking event loop
- Increased worker count (5) to leverage multiple CPU cores

Run: python -m uvicorn app:app --host 0.0.0.0 --port 8000 --workers 5
"""

import asyncio
import time
import concurrent.futures
from typing import Any, Dict, List

from fastapi import FastAPI, Path
from pydantic import BaseModel

app = FastAPI(title="FastAPI Scaling v1-1k")

# Thread pool for CPU-bound tasks
executor = concurrent.futures.ThreadPoolExecutor(max_workers=4)

# Pre-generated test data (1000 items in memory)
TEST_ITEMS = [
    {
        "id": i,
        "name": f"Item {i}",
        "description": "Lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod tempor incididunt ut labore et dolore magna aliqua.",
        "category": "electronics",
        "price": 99.99 + i * 0.5,
        "tags": ["tag1", "tag2", "tag3", "tag4", "tag5"],
        "metadata": {
            "created_at": "2025-01-01T00:00:00Z",
            "updated_at": "2025-01-15T10:30:00Z",
            "version": 1,
            "stock": 150 + i,
            "sku": f"SKU-{i:03d}-ABC",
        },
        "nested_data": {
            "field1": f"value1_{i}",
            "field2": f"value2_{i}",
            "field3": f"value3_{i}",
            "array": [1, 2, 3, 4, 5],
        },
    }
    for i in range(1000)
]


class ComputeRequest(BaseModel):
    """Request schema for compute endpoint"""

    numbers: List[int]
    operation: str = "fibonacci"
    iterations: int = 25


class ComputeResponse(BaseModel):
    """Response schema for compute endpoint"""

    operation: str
    iterations: int
    results: List[int]
    computation_time_ms: float
    status: str


@app.get("/health")
async def health_check() -> Dict[str, Any]:
    """
    Health check endpoint - minimal response
    Response size: ~50 bytes
    """
    return {"status": "ok", "timestamp": int(time.time())}


@app.get("/api/data/{id}")
async def get_data(id: int = Path(..., ge=0)) -> Dict[str, Any]:
    """
    Simple in-memory lookup endpoint
    Returns fixed ~1KB response

    Args:
        id: Item ID (0-999), wraps around for any value

    Response size: ~1000 bytes
    """
    # Wrap ID to 0-999 range
    item_id = id % 1000
    item = TEST_ITEMS[item_id]
    return item


def fibonacci_iterative(n: int) -> int:
    """
    Iterative Fibonacci implementation (optimized)
    Used as CPU-bound workload for performance testing
    """
    if n <= 1:
        return n
    a, b = 0, 1
    for _ in range(2, n + 1):
        a, b = b, a + b
    return b


def compute_fibonacci_sequence(iterations: int) -> List[int]:
    """
    Compute Fibonacci sequence using iterative method
    """
    return [fibonacci_iterative(i) for i in range(iterations)]


@app.post("/api/compute")
async def compute(request: ComputeRequest) -> ComputeResponse:
    """
    CPU-intensive compute endpoint with async threading
    Performs iterative Fibonacci calculation in thread pool

    Args:
        request: ComputeRequest with operation type and iterations count

    Response size: ~800 bytes
    Expected response time: ~1-2ms (optimized)
    """
    start_time = time.perf_counter()

    # Run CPU-bound computation in thread pool to avoid blocking event loop
    loop = asyncio.get_event_loop()
    results = await loop.run_in_executor(
        executor, compute_fibonacci_sequence, request.iterations
    )

    end_time = time.perf_counter()
    computation_time_ms = (end_time - start_time) * 1000.0

    return ComputeResponse(
        operation=request.operation,
        iterations=request.iterations,
        results=results,
        computation_time_ms=computation_time_ms,
        status="completed",
    )


@app.get("/")
async def root() -> Dict[str, str]:
    """Root endpoint"""
    return {"message": "FastAPI Scaling v1-1k. See /docs for available endpoints."}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000, workers=5)
