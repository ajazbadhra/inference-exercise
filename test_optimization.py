import time
from optimized_inference import OptimizedInferenceServer, simulate_concurrent_traffic

# Quick sanity test: should be faster than baseline by a margin
if __name__ == "__main__":
    server = OptimizedInferenceServer(max_batch_size=32, batch_timeout_ms=10)
    metrics = simulate_concurrent_traffic(server, num_requests=100, num_threads=10)
    print(metrics)
    # Basic assertions (may be tuned depending on environment)
    assert metrics['throughput'] > 25, "Throughput target not met (expected >25 req/s)"
    assert metrics['p99_latency'] < 0.2, "P99 latency target not met (<200ms)"
    print("Tests passed")
    server.shutdown()