"""
Fast API Scaling Project - v0: Baseline

Minimal FastAPI application with mixed endpoints for scaling benchmark.
Endpoints:
1. GET /health - Minimal health check
2. GET /api/data/{id} - Simple in-memory lookup (fixed ~1KB response)
3. POST /api/compute - CPU-intensive compute (fixed ~800B response)

No optimization applied - serves as baseline to identify bottlenecks.

Run: python -m uvicorn app:app --host 0.0.0.0 --port 8000 --workers 1
"""

import time
from typing import Any, Dict, List

from fastapi import FastAPI, Path
from pydantic import BaseModel

app = FastAPI(title="FastAPI Scaling v0-baseline")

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


def fibonacci(n: int) -> int:
    """
    Recursive Fibonacci implementation (intentionally unoptimized)
    Used as CPU-bound workload for performance testing
    """
    if n <= 1:
        return n
    return fibonacci(n - 1) + fibonacci(n - 2)


@app.post("/api/compute")
async def compute(request: ComputeRequest) -> ComputeResponse:
    """
    CPU-intensive compute endpoint
    Performs recursive Fibonacci calculation

    Args:
        request: ComputeRequest with operation type and iterations count

    Response size: ~800 bytes
    Expected response time: ~10-15ms
    """
    start_time = time.perf_counter()

    # Compute Fibonacci sequence
    results = [fibonacci(i) for i in range(request.iterations)]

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
    return {
        "message": "FastAPI Scaling v0-baseline. See /docs for available endpoints."
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000, workers=1)
