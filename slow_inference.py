import time
import random
from typing import List

class SlowModel:
    """Simulates a model that's slow due to poor batching"""

    def __init__(self):
        self.model_load_time = 0.1  # 100ms overhead per call
        self.per_token_time = 0.001  # 1ms per token

    def generate(self, prompt: str, max_tokens: int = 50) -> str:
        """Generate text one request at a time (slow!)"""
        time.sleep(self.model_load_time)  # Setup overhead
        time.sleep(self.per_token_time * max_tokens)  # Generation
        return f"Generated response for: {prompt[:20]}..."


class InferenceServer:
    def __init__(self):
        self.model = SlowModel()
        self.requests_processed = 0

    def process_request(self, prompt: str) -> dict:
        start = time.time()
        response = self.model.generate(prompt)
        latency = time.time() - start
        self.requests_processed += 1
        return {
            "response": response,
            "latency": latency
        }


def simulate_traffic(server: InferenceServer, num_requests: int = 100):
    """Simulate concurrent requests"""
    latencies = []
    start = time.time()

    for i in range(num_requests):
        result = server.process_request(f"Request {i}: Tell me about AI")
        latencies.append(result["latency"])

    total_time = time.time() - start
    return {
        "total_time": total_time,
        "avg_latency": sum(latencies) / len(latencies),
        "p99_latency": sorted(latencies)[int(0.99 * len(latencies))],
        "throughput": num_requests / total_time
    }


if __name__ == "__main__":
    server = InferenceServer()
    metrics = simulate_traffic(server, num_requests=100)

    print(f"Baseline Performance:")
    print(f"  Total time: {metrics['total_time']:.2f}s")
    print(f"  Avg latency: {metrics['avg_latency']*1000:.2f}ms")
    print(f"  P99 latency: {metrics['p99_latency']*1000:.2f}ms")
    print(f"  Throughput: {metrics['throughput']:.2f} req/s")