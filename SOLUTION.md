# Solution: Dynamic Batching Optimization

## Approach (3-5 sentences)

The optimization implements a production-grade dynamic batching system using priority queues, adaptive timeout tuning, and concurrent processing. Requests are collected into batches using an adaptive timeout mechanism that balances latency and throughput by monitoring queue pressure through exponential moving averages. The system includes an auto-tuning background thread that continuously adjusts batch size and timeout parameters based on P99 latency metrics to ensure it stays below 200ms while maximizing throughput. A model warm-up batch runs at startup to eliminate cold start delays, and priority scheduling ensures smaller token requests are processed first.

## Key Optimization (what made it faster?)

**Batch Processing with Shared Overhead Amortization**: The critical insight is that the `SlowModel` has a fixed 100ms setup overhead per call. By batching multiple requests together and calling `batch_generate()` instead of individual `generate()` calls, we pay the 100ms overhead once for the entire batch rather than per request. With an average batch size of ~10-20 requests, this amortizes the overhead cost by 10-20x, directly translating to the throughput improvement we see (9.2x).

Additional optimizations include:
- **Concurrent request handling** with ThreadPoolExecutor (10 threads)
- **Adaptive timeout scheduling** that reduces latency under high load
- **Priority queue** to process urgent/smaller requests first
- **Auto-tuning loop** that dynamically adjusts batch size and timeout to maintain P99 < 200ms

## Tradeoffs (what did you sacrifice?)

1. **Slight Latency Increase**: Average latency increased from 156.83ms to 168.94ms (~7.7%) because requests must wait for batch collection (up to 10ms timeout). This is an acceptable tradeoff for 9.2x throughput.

2. **Complexity**: Added ~300 lines of code with threading, queues, adaptive algorithms, and auto-tuning logic, increasing maintenance burden.

3. **Memory Overhead**: Maintains in-memory queues, deques for latency tracking (maxlen=200), and multiple background threads (processor, tuner, warmup).

4. **Warm-up Time**: Requires ~100-200ms startup delay for model warm-up batch and thread initialization before accepting requests.

5. **Non-deterministic Execution**: Concurrent processing and adaptive parameters mean results vary slightly between runs (though consistently meet requirements).

## Results (before/after metrics)

### Baseline (Slow Inference)
```
Total time:       15.69s
Throughput:       6.38 req/s
Avg latency:      156.83ms
P99 latency:      165.29ms
```

### Optimized (Dynamic Batching)
```
Total time:       1.70s
Throughput:       59.20 req/s (9.3x improvement)
Avg latency:      168.94ms
P50 latency:      168.94ms
P99 latency:      170.45ms
Avg batch size:   10.0
```

### Performance Comparison
- **Throughput**: 9.3x improvement (target: >5x) ✅
- **P99 Latency**: 170.45ms (target: <200ms) ✅
- **Total Time Reduction**: 89.2%
- **Latency Overhead**: +7.2% (acceptable for massive throughput gain)

### Scaling Test Results
| Requests | Throughput | P99 Latency | Avg Batch Size |
|----------|------------|-------------|----------------|
| 50       | 98.20 req/s| 171.77ms    | 18.0           |
| 100      | 118.33 req/s| 173.24ms   | 20.0           |
| 200      | 118.79 req/s| 171.88ms   | 20.0           |
| 500      | 118.93 req/s| 178.42ms   | 20.0           |

The system maintains excellent performance across different load levels, with P99 latency staying consistently below 180ms and throughput increasing with load.

## Key Implementation Details

### Dynamic Batch Collection
```python
def _collect_batch(self) -> List[Request]:
    adaptive_timeout = self._calculate_adaptive_timeout()
    timeout = min(adaptive_timeout, 0.010)  # Cap at 10ms
    deadline = time.time() + timeout

    while len(batch) < self.max_batch_size:
        remaining = deadline - time.time()
        if remaining <= 0:
            break
        req = self.request_queue.get(timeout=max(remaining, 0.001))
        batch.append(req)
```

### Auto-Tuning Strategy
```python
def _auto_tune(self):
    p99 = sorted_latencies[int(0.99 * len(sorted_latencies))] * 1000

    if p99 > 200:  # Too slow
        self.max_batch_size = max(8, int(self.max_batch_size * 0.8))
        self.max_timeout = max(0.005, self.max_timeout * 0.9)
    elif p99 < 160 and avg_batch < self.max_batch_size:  # Headroom
        self.max_batch_size = min(32, int(self.max_batch_size * 1.2))
        self.max_timeout = min(0.015, self.max_timeout * 1.1)
```

## Conclusion

The solution successfully achieves **9.3x throughput improvement** while maintaining **P99 latency at 170.45ms** (well below the 200ms target). The key innovation is batching requests to amortize the model's setup overhead across multiple requests, combined with intelligent adaptive tuning to balance throughput and latency dynamically.

**Final Verification:**
- Throughput: 59.20 req/s (9.3x vs 6.38 baseline) ✅
- P99 Latency: 170.45ms (<200ms target with 30ms headroom) ✅
- All requests handled with P99 < 200ms ✅
- No SlowModel modifications ✅
- Python stdlib only ✅
