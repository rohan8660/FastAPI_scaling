# Endpoint Specification

This document defines the fixed-response-size endpoints used across all scaling iterations. Each endpoint is deterministic and returns a consistent response size to ensure reproducible benchmarking.

---

## Endpoint Definitions

### 1. Health Check
**Endpoint**: `GET /health`

**Purpose**: Minimal response for baseline latency measurement and load test connectivity validation.

**Response Body** (fixed ~50B):
```json
{
  "status": "ok",
  "timestamp": 1234567890
}
```

**Response Time Target**: <1ms (should be near-instant)

**Use In Load Test**: Optional, used to validate endpoint connectivity before full load test

---

### 2. Simple Data Retrieval (In-Memory Lookup)
**Endpoint**: `GET /api/data/{id}`

**Purpose**: Fast in-memory lookup to test cache performance and basic I/O latency.

**URL Parameters**:
- `id` (int): Item ID (0-999, wraps around for any input)

**Response Body** (fixed ~1000B):
```json
{
  "id": 123,
  "name": "Item 123",
  "description": "Lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod tempor incididunt ut labore et dolore magna aliqua.",
  "category": "electronics",
  "price": 99.99,
  "tags": ["tag1", "tag2", "tag3", "tag4", "tag5"],
  "metadata": {
    "created_at": "2025-01-01T00:00:00Z",
    "updated_at": "2025-01-15T10:30:00Z",
    "version": 1,
    "stock": 150,
    "sku": "SKU-123-ABC"
  },
  "nested_data": {
    "field1": "value1",
    "field2": "value2",
    "field3": "value3",
    "array": [1, 2, 3, 4, 5]
  }
}
```

**Response Time Target**: <5ms (v0), <2ms (v1+)

**Load Test Distribution**: 70% of requests (most common endpoint)

**Implementation Notes**:
- Pre-generate 1000 items in memory at startup
- Use modulo operator to wrap ID: `item = items[id % 1000]`
- No database calls, pure in-memory lookup
- Return same response structure regardless of ID (for deterministic sizing)

---

### 3. Compute-Heavy Endpoint
**Endpoint**: `POST /api/compute`

**Purpose**: CPU-bound operation to test worker saturation and async handling of blocking operations.

**Request Body** (fixed ~200B):
```json
{
  "numbers": [1, 2, 3, 4, 5, 10, 15, 20],
  "operation": "fibonacci",
  "iterations": 25
}
```

**Response Body** (fixed ~800B):
```json
{
  "operation": "fibonacci",
  "iterations": 25,
  "results": [1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 610],
  "computation_time_ms": 12.5,
  "status": "completed"
}
```

**Expected Compute Time**: ~10-15ms per request (intentionally slow to stress-test concurrency)

**Response Time Target**: <20ms (v0), <15ms (v1+) [including queue time]

**Load Test Distribution**: 20% of requests

**Implementation Notes**:
- **Operation**: Recursive Fibonacci (intentionally unoptimized to consume CPU)
- **Parameter**: `iterations` determines recursion depth (fixed at 25 for reproducibility)
- Use `@app.post()` with body validation
- Can be moved to async + thread pool in later iterations
- Simulate deterministic timing (can add small random jitter ±10% if needed)

**Compute Pseudocode**:
```python
def fibonacci(n):
    if n <= 1:
        return n
    return fibonacci(n-1) + fibonacci(n+1)

result = [fibonacci(i) for i in range(iterations)]
```

---

### 4. Optional: Database Lookup (SQLite)
**Endpoint**: `GET /api/db-lookup/{id}`

**Purpose** (only if it shows <10% latency impact): Test persistence layer overhead

**Note**: This endpoint is OPTIONAL.
- Phase 0: Do NOT include; establish in-memory baseline
- Phase 1+: Add if exploring persistence impact; remove if >10% latency cost to overall system

**Response Body** (fixed ~500B):
```json
{
  "id": 123,
  "db_stored_value": "database_item_123",
  "timestamp": "2025-01-15T10:30:00Z",
  "indexed_field": "abc123"
}
```

**Database Setup** (if used):
- SQLite file: `data.db`
- Table: `items(id INT PRIMARY KEY, db_stored_value TEXT, timestamp TEXT, indexed_field TEXT)`
- Pre-populate with 1000 rows
- Index on `id` column

---

## Response Size Validation

Each endpoint must return a **consistent response size** (±5% tolerance):

| Endpoint | Target Size (bytes) | Tolerance |
|----------|-------------------|-----------|
| `/health` | 50 | ±2.5B |
| `/api/data/{id}` | 1000 | ±50B |
| `/api/compute` | 800 | ±40B |
| `/api/db-lookup/{id}` (optional) | 500 | ±25B |

**Validation Method**: 
- After serialization to JSON, measure response body byte length
- Log warning if any response deviates >5% from target
- Fail test if >1% of responses are outside tolerance

---

## Endpoint Behavior Summary

| Endpoint | Type | Latency (v0) | Latency (v1+) | CPU | I/O | Cacheability |
|----------|------|--------------|---------------|-----|-----|--------------|
| `/health` | GET | <1ms | <1ms | ✓✓✓ | None | High |
| `/api/data/{id}` | GET | <5ms | <2ms | ✓ | None | High |
| `/api/compute` | POST | <20ms | <15ms | ✗ (CPU-intensive) | None | Low |
| `/api/db-lookup/{id}` | GET | <30ms | <10ms | ✓ | ✓ (DB) | Medium |

---

## Load Test Endpoint Distribution

**Recommended mix for realistic load**:
- 70% `GET /api/data/{id}` (varies id 0-999 randomly)
- 20% `POST /api/compute` (fixed body)
- 5% `GET /health` (connectivity check)
- 5% `GET /api/db-lookup/{id}` (if endpoint is enabled)

**Rationale**: Simulate real-world pattern where reads >> writes, with occasional heavy computation.

---

## Metrics Collected Per Endpoint

For each endpoint across all requests:

1. **Throughput**: Requests/sec
2. **Latency**: P50, P95, P99, Max (milliseconds)
3. **Error Rate**: % of requests failing (non-2xx status)
4. **Response Size**: Average bytes (should match spec ±5%)

---

## Endpoint Determinism & Reproducibility

**Key Properties**:

1. **No randomness in response**: Given same input, same response always (except timestamps which should be client-time-aware)
2. **No shared state mutations**: Each request is independent
3. **Fixed compute cost**: Fibonacci(25) always ~12-15ms per request
4. **No background tasks or side effects**: Endpoint just computes & returns
5. **Immutable pre-computed data**: 1000 items loaded at startup, never modified during load test

**Why This Matters**:
- Reproducible benchmarking: Run same test twice, get ~same results
- Profiling accuracy: Hotspots remain constant across runs
- Trend analysis: Can compare v0 → v1 → v2 with confidence that differences are due to code changes, not variance

---

## Schema Validation

Each response is validated against its JSON schema to ensure:
- All required fields present
- Field types correct
- Response is valid JSON (no parsing errors)
- Size is within tolerance

This validation is performed by the load test harness automatically.

---

## Future Endpoint Considerations (Phase 5+)

- **Authenticated endpoints**: Add `Authorization: Bearer token` headers
- **Streaming responses**: Large paginated result sets
- **WebSocket endpoints**: Real-time bidirectional communication
- **File upload/download**: Binary I/O workload
