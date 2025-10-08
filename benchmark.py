import time
import concurrent.futures
import statistics
from typing import Dict

# Import both implementations
from slow_inference import InferenceServer as BaselineServer
from slow_inference import simulate_traffic as baseline_simulate
from optimized_inference import OptimizedInferenceServer, simulate_concurrent_traffic


class BenchmarkRunner:
    """Comprehensive benchmarking utility"""

    # ==========================================================
    # BASELINE BENCHMARK
    # ==========================================================
    @staticmethod
    def run_baseline_benchmark(num_requests: int = 100) -> Dict:
        print("\n" + "=" * 60)
        print("BASELINE SERVER BENCHMARK")
        print("=" * 60)

        server = BaselineServer()

        print("Warming up baseline server...")
        for i in range(5):
            server.process_request(f"Warmup {i}")

        print(f"Running baseline benchmark ({num_requests} requests)...")
        start_time = time.time()
        metrics = baseline_simulate(server, num_requests)
        total_time = time.time() - start_time

        metrics["total_time"] = total_time
        print(f"\n📊 Baseline Results:")
        print(f"  Total time: {total_time:.2f}s")
        print(f"  Throughput: {metrics['throughput']:.2f} req/s")
        print(f"  Avg latency: {metrics['avg_latency']*1000:.2f}ms")
        print(f"  P99 latency: {metrics['p99_latency']*1000:.2f}ms")

        return metrics

    # ==========================================================
    # OPTIMIZED BENCHMARK
    # ==========================================================
    @staticmethod
    def run_optimized_benchmark(
        num_requests: int = 100, num_threads: int = 10, config: Dict = None
    ) -> Dict:
        if config is None:
            config = {"max_batch_size": 32, "batch_timeout_ms": 10}

        print("\n" + "=" * 60)
        print("OPTIMIZED SERVER BENCHMARK")
        print("=" * 60)
        print(
            f"Configuration: Batch Size={config['max_batch_size']}, Timeout={config['batch_timeout_ms']}ms"
        )

        server = OptimizedInferenceServer(**config)

        print("Warming up optimized server...")
        for i in range(10):
            server.process_request(f"Warmup {i}")

        print(f"Running optimized benchmark ({num_requests} requests, {num_threads} threads)...")
        start_time = time.time()
        metrics = simulate_concurrent_traffic(server, num_requests, num_threads)
        total_time = time.time() - start_time

        # 🔧 Normalize keys
        metrics["total_time"] = total_time
        if "p50_latency" not in metrics:
            sorted_lat = sorted(metrics.get("latencies", []))
            if sorted_lat:
                metrics["p50_latency"] = sorted_lat[int(0.5 * len(sorted_lat))]
            else:
                metrics["p50_latency"] = metrics["avg_latency"]

        print(f"\n📊 Optimized Results:")
        print(f"  Total time: {total_time:.2f}s")
        print(f"  Throughput: {metrics['throughput']:.2f} req/s")
        print(f"  Avg latency: {metrics['avg_latency']*1000:.2f}ms")
        print(f"  P50 latency: {metrics['p50_latency']*1000:.2f}ms")
        print(f"  P99 latency: {metrics['p99_latency']*1000:.2f}ms")
        print(f"  Avg batch size: {metrics['avg_batch_size']:.1f}")

        server.shutdown()
        return metrics

    # ==========================================================
    # COMPARISON
    # ==========================================================
    @staticmethod
    def compare_results(baseline: Dict, optimized: Dict) -> Dict:
        improvement = {
            "throughput_multiplier": optimized["throughput"] / baseline["throughput"],
            "latency_reduction": (baseline["avg_latency"] - optimized["avg_latency"])
            / baseline["avg_latency"]
            * 100,
            "p99_comparison": optimized["p99_latency"] / baseline["p99_latency"],
            "time_reduction": (baseline["total_time"] - optimized["total_time"])
            / baseline["total_time"]
            * 100,
        }

        print("\n" + "=" * 60)
        print("PERFORMANCE COMPARISON")
        print("=" * 60)

        print("\n📈 Throughput:")
        print(f"  Baseline: {baseline['throughput']:.2f} req/s")
        print(f"  Optimized: {optimized['throughput']:.2f} req/s")
        print(f"  Improvement: {improvement['throughput_multiplier']:.1f}x")

        print("\n⚡ Average Latency:")
        print(f"  Baseline: {baseline['avg_latency']*1000:.2f}ms")
        print(f"  Optimized: {optimized['avg_latency']*1000:.2f}ms")
        print(f"  Reduction: {improvement['latency_reduction']:.1f}%")

        print("\n🎯 P99 Latency:")
        print(f"  Baseline: {baseline['p99_latency']*1000:.2f}ms")
        print(f"  Optimized: {optimized['p99_latency']*1000:.2f}ms")
        print(f"  Ratio: {improvement['p99_comparison']:.2f}x")

        print("\n⏱️ Total Time:")
        print(f"  Baseline: {baseline['total_time']:.2f}s")
        print(f"  Optimized: {optimized['total_time']:.2f}s")
        print(f"  Reduction: {improvement['time_reduction']:.1f}%")

        return improvement

    # ==========================================================
    # SCALING TEST
    # ==========================================================
    @staticmethod
    def run_scaling_test():
        print("\n" + "=" * 60)
        print("SCALING TEST")
        print("=" * 60)

        request_counts = [50, 100, 200, 500]
        results = []

        for count in request_counts:
            print(f"\nTesting with {count} requests...")
            server = OptimizedInferenceServer(max_batch_size=32, batch_timeout_ms=10)
            metrics = simulate_concurrent_traffic(server, count, num_threads=20)
            server.shutdown()

            results.append(
                {
                    "requests": count,
                    "throughput": metrics["throughput"],
                    "p99_latency": metrics["p99_latency"] * 1000,
                    "avg_batch_size": metrics["avg_batch_size"],
                }
            )

            print(f"  Throughput: {metrics['throughput']:.2f} req/s")
            print(f"  P99 latency: {metrics['p99_latency']*1000:.2f}ms")
            print(f"  Avg batch size: {metrics['avg_batch_size']:.1f}")

        print("\n📊 Scaling Summary:")
        print("Requests | Throughput | P99 Latency | Avg Batch")
        print("-" * 50)
        for r in results:
            print(
                f"{r['requests']:8d} | {r['throughput']:10.2f} | {r['p99_latency']:11.2f}ms | {r['avg_batch_size']:9.1f}"
            )

        return results


# ==========================================================
# MAIN ENTRY
# ==========================================================
def run_comprehensive_benchmark():
    print("=" * 60)
    print("COMPREHENSIVE BENCHMARK SUITE")
    print("=" * 60)
    print("Comparing Baseline vs Optimized Inference Server")

    runner = BenchmarkRunner()

    # 1️⃣ Basic comparison
    print("\n" + "=" * 60)
    print("1. BASIC PERFORMANCE COMPARISON")
    print("=" * 60)
    baseline = runner.run_baseline_benchmark(100)
    optimized = runner.run_optimized_benchmark(100, 10)
    improvement = runner.compare_results(baseline, optimized)

    # 2️⃣ Scaling test
    print("\n" + "=" * 60)
    print("2. SCALING TEST")
    print("=" * 60)
    runner.run_scaling_test()

    print("\n" + "=" * 60)
    print("FINAL SUMMARY")
    print("=" * 60)
    print(f"✅ Throughput improvement: {improvement['throughput_multiplier']:.1f}x (Target >5x)")
    print(f"✅ P99 latency: {optimized['p99_latency']*1000:.2f}ms (Target <200ms)")

    if improvement["throughput_multiplier"] > 5 and optimized["p99_latency"] * 1000 < 200:
        print("\n🎉 SUCCESS: All requirements met!")
    else:
        print("\n⚠️  Some targets not achieved — consider tuning thresholds.")


if __name__ == "__main__":
    run_comprehensive_benchmark()