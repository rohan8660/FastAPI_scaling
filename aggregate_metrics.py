#!/usr/bin/env python3
"""Aggregate three run metrics files into aggregated metrics file"""

import json
import os
import shutil
from statistics import mean

# Load the three run files
runs_data = []
for i in range(1, 4):
    with open(f'metrics_v1_run{i}.json', 'r') as f:
        runs_data.append(json.load(f))

# Aggregate
aggregated = {
    'metadata': {
        'version': 'v1',
        'runs': 3,
        'timestamp': runs_data[0]['metadata']['timestamp'],
        'target_rps': 1000
    },
    'summary': {
        'successful_requests_total': sum(r['summary']['successful_requests'] for r in runs_data),
        'failed_requests_total': sum(r['summary']['failed_requests'] for r in runs_data),
        'error_rate_percent': mean([r['summary']['error_rate_percent'] for r in runs_data]),
        'actual_rps_avg': mean([r['summary']['actual_rps'] for r in runs_data])
    },
    'latency_ms': {
        'p50': mean([r['latency_ms']['p50'] for r in runs_data]),
        'p95': mean([r['latency_ms']['p95'] for r in runs_data]),
        'p99': mean([r['latency_ms']['p99'] for r in runs_data]),
        'max': max([r['latency_ms']['max'] for r in runs_data]),
        'mean': mean([r['latency_ms']['mean'] for r in runs_data])
    },
    'resources': {
        'cpu_avg_percent': mean([r['resources']['cpu_avg_percent'] for r in runs_data]),
        'cpu_peak_percent': max([r['resources']['cpu_peak_percent'] for r in runs_data]),
        'memory_avg_mb': mean([r['resources']['memory_avg_mb'] for r in runs_data]),
        'memory_peak_mb': max([r['resources']['memory_peak_mb'] for r in runs_data])
    },
    'runs': [
        {
            'run_number': i + 1,
            'rps': runs_data[i]['summary']['actual_rps'],
            'p50_ms': runs_data[i]['latency_ms']['p50'],
            'p99_ms': runs_data[i]['latency_ms']['p99'],
            'error_rate_percent': runs_data[i]['summary']['error_rate_percent']
        }
        for i in range(3)
    ]
}

# Remove old directory if it exists
if os.path.isdir('metrics_v1.json'):
    shutil.rmtree('metrics_v1.json')

# Write aggregated file
with open('metrics_v1.json', 'w') as f:
    json.dump(aggregated, f, indent=2)

print('✓ Aggregated metrics_v1.json created')
print(f"  Actual RPS (avg): {aggregated['summary']['actual_rps_avg']:.1f}")
print(f"  P99 Latency: {aggregated['latency_ms']['p99']:.2f}ms")
print(f"  Error Rate: {aggregated['summary']['error_rate_percent']:.2f}%")
