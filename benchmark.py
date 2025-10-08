# """
# Benchmark Comparison Script
# Compares baseline vs optimized inference server performance
# """

# import time
# import sys
# import concurrent.futures
# from typing import Dict, List
# import statistics

# # Import both implementations
# from slow_inference import InferenceServer as BaselineServer
# from slow_inference import simulate_traffic as baseline_simulate
# from optimized_inference import OptimizedInferenceServer, simulate_concurrent_traffic

# class BenchmarkRunner:
#     """Comprehensive benchmarking utility"""
    
#     @staticmethod
#     def run_baseline_benchmark(num_requests: int = 100) -> Dict:
#         """Run benchmark on baseline server"""
#         print("\n" + "="*60)
#         print("BASELINE SERVER BENCHMARK")
#         print("="*60)
        
#         server = BaselineServer()
        
#         # Warmup
#         print("Warming up baseline server...")
#         for i in range(5):
#             server.process_request(f"Warmup {i}")
        
#         # Run benchmark
#         print(f"Running baseline benchmark ({num_requests} requests)...")
#         start_time = time.time()
        
#         metrics = baseline_simulate(server, num_requests)
        
#         print(f"\n📊 Baseline Results:")
#         print(f"  Total time: {metrics['total_time']:.2f}s")
#         print(f"  Throughput: {metrics['throughput']:.2f} req/s")
#         print(f"  Avg latency: {metrics['avg_latency']*1000:.2f}ms")
#         print(f"  P99 latency: {metrics['p99_latency']*1000:.2f}ms")
        
#         return metrics
    
#     @staticmethod
#     def run_optimized_benchmark(num_requests: int = 100, 
#                               num_threads: int = 10,
#                               config: Dict = None) -> Dict:
#         """Run benchmark on optimized server"""
#         if config is None:
#             config = {"max_batch_size": 32, "batch_timeout_ms": 10}
        
#         print("\n" + "="*60)
#         print("OPTIMIZED SERVER BENCHMARK")
#         print("="*60)
#         print(f"Configuration: Batch Size={config['max_batch_size']}, "
#               f"Timeout={config['batch_timeout_ms']}ms")
        
#         server = OptimizedInferenceServer(**config)
        
#         # Warmup
#         print("Warming up optimized server...")
#         for i in range(10):
#             server.process_request(f"Warmup {i}")
        
#         # Run benchmark
#         print(f"Running optimized benchmark ({num_requests} requests, {num_threads} threads)...")
        
#         metrics = simulate_concurrent_traffic(server, num_requests, num_threads)
        
#         print(f"\n📊 Optimized Results:")
#         print(f"  Total time: {metrics['total_time']:.2f}s")
#         print(f"  Throughput: {metrics['throughput']:.2f} req/s")
#         print(f"  Avg latency: {metrics['avg_latency']*1000:.2f}ms")
#         print(f"  P50 latency: {metrics['p50_latency']*1000:.2f}ms")
#         print(f"  P99 latency: {metrics['p99_latency']*1000:.2f}ms")
#         print(f"  Avg batch size: {metrics['avg_batch_size']:.1f}")
        
#         server.shutdown()
        
#         return metrics
    
#     @staticmethod
#     def compare_results(baseline: Dict, optimized: Dict) -> Dict:
#         """Compare and analyze results"""
#         improvement = {
#             "throughput_multiplier": optimized["throughput"] / baseline["throughput"],
#             "latency_reduction": (baseline["avg_latency"] - optimized["avg_latency"]) / baseline["avg_latency"] * 100,
#             "p99_comparison": optimized["p99_latency"] / baseline["p99_latency"],
#             "time_reduction": (baseline["total_time"] - optimized["total_time"]) / baseline["total_time"] * 100
#         }
        
#         print("\n" + "="*60)
#         print("PERFORMANCE COMPARISON")
#         print("="*60)
        
#         print("\n📈 Throughput:")
#         print(f"  Baseline: {baseline['throughput']:.2f} req/s")
#         print(f"  Optimized: {optimized['throughput']:.2f} req/s")
#         print(f"  Improvement: {improvement['throughput_multiplier']:.1f}x")
        
#         print("\n⚡ Average Latency:")
#         print(f"  Baseline: {baseline['avg_latency']*1000:.2f}ms")
#         print(f"  Optimized: {optimized['avg_latency']*1000:.2f}ms")
#         print(f"  Reduction: {improvement['latency_reduction']:.1f}%")
        
#         print("\n🎯 P99 Latency:")
#         print(f"  Baseline: {baseline['p99_latency']*1000:.2f}ms")
#         print(f"  Optimized: {optimized['p99_latency']*1000:.2f}ms")
#         print(f"  Ratio: {improvement['p99_comparison']:.2f}x")
        
#         print("\n⏱️ Total Time:")
#         print(f"  Baseline: {baseline['total_time']:.2f}s")
#         print(f"  Optimized: {optimized['total_time']:.2f}s")
#         print(f"  Reduction: {improvement['time_reduction']:.1f}%")
        
#         return improvement
    
#     @staticmethod
#     def run_scaling_test():
#         """Test how performance scales with load"""
#         print("\n" + "="*60)
#         print("SCALING TEST")
#         print("="*60)
        
#         request_counts = [50, 100, 200, 500]
#         results = []
        
#         for count in request_counts:
#             print(f"\nTesting with {count} requests...")
            
#             server = OptimizedInferenceServer(max_batch_size=32, batch_timeout_ms=10)
#             metrics = simulate_concurrent_traffic(server, count, num_threads=20)
#             server.shutdown()
            
#             results.append({
#                 "requests": count,
#                 "throughput": metrics["throughput"],
#                 "p99_latency": metrics["p99_latency"] * 1000,
#                 "avg_batch_size": metrics["avg_batch_size"]
#             })
            
#             print(f"  Throughput: {metrics['throughput']:.2f} req/s")
#             print(f"  P99 latency: {metrics['p99_latency']*1000:.2f}ms")
#             print(f"  Avg batch size: {metrics['avg_batch_size']:.1f}")
        
#         print("\n📊 Scaling Summary:")
#         print("Requests | Throughput | P99 Latency | Avg Batch")
#         print("-" * 50)
#         for r in results:
#             print(f"{r['requests']:8d} | {r['throughput']:10.2f} | {r['p99_latency']:11.2f}ms | {r['avg_batch_size']:9.1f}")
        
#         return results
    
#     @staticmethod
#     def run_latency_percentiles_test(num_requests: int = 200):
#         """Detailed latency percentile analysis"""
#         print("\n" + "="*60)
#         print("LATENCY PERCENTILE ANALYSIS")
#         print("="*60)
        
#         server = OptimizedInferenceServer(max_batch_size=32, batch_timeout_ms=10)
        
#         latencies = []
#         with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
#             futures = [
#                 executor.submit(server.process_request, f"Request {i}")
#                 for i in range(num_requests)
#             ]
            
#             for future in concurrent.futures.as_completed(futures):
#                 result = future.result()
#                 latencies.append(result["latency"] * 1000)  # Convert to ms
        
#         server.shutdown()
        
#         # Calculate percentiles
#         sorted_latencies = sorted(latencies)
#         percentiles = [50, 75, 90, 95, 99, 99.9]
        
#         print(f"\nLatency Distribution ({num_requests} requests):")
#         print("-" * 40)
#         print(f"Min: {min(latencies):.2f}ms")
#         print(f"Max: {max(latencies):.2f}ms")
#         print(f"Mean: {statistics.mean(latencies):.2f}ms")
#         print(f"Median: {statistics.median(latencies):.2f}ms")
#         print(f"StdDev: {statistics.stdev(latencies):.2f}ms")
        
#         print("\nPercentiles:")
#         for p in percentiles:
#             idx = int(p / 100 * len(sorted_latencies))
#             idx = min(idx, len(sorted_latencies) - 1)
#             print(f"  P{p}: {sorted_latencies[idx]:.2f}ms")
        
#         return latencies

# def run_comprehensive_benchmark():
#     """Run all benchmarks and generate comprehensive report"""
#     print("="*60)
#     print("COMPREHENSIVE BENCHMARK SUITE")
#     print("="*60)
#     print("Comparing Baseline vs Optimized Inference Server")
    
#     runner = BenchmarkRunner()
    
#     # 1. Basic comparison
#     print("\n" + "="*60)
#     print("1. BASIC PERFORMANCE COMPARISON")
#     print("="*60)
    
#     baseline_metrics = runner.run_baseline_benchmark(100)
#     optimized_metrics = runner.run_optimized_benchmark(100, 10)
#     improvement = runner.compare_results(baseline_metrics, optimized_metrics)
    
#     # 2. Scaling test
#     print("\n" + "="*60)
#     print("2. SCALING TEST")
#     print("="*60)
#     scaling_results = runner.run_scaling_test()
    
#     # 3. Latency distribution
#     print("\n" + "="*60)
#     print("3. LATENCY DISTRIBUTION")
#     print("="*60)
#     latency_distribution = runner.run_latency_percentiles_test(200)
    
#     # 4. Different configurations
#     print("\n" + "="*60)
#     print("4. CONFIGURATION COMPARISON")
#     print("="*60)
    
#     configs = [
#         {"max_batch_size": 8, "batch_timeout_ms": 5, "name": "Small Batch"},
#         {"max_batch_size": 16, "batch_timeout_ms": 10, "name": "Medium Batch"},
#         {"max_batch_size": 32, "batch_timeout_ms": 10, "name": "Large Batch"},
#         {"max_batch_size": 64, "batch_timeout_ms": 20, "name": "Extra Large Batch"},
#     ]
    
#     config_results = []
#     for config in configs:
#         print(f"\nTesting {config['name']} configuration...")
#         name = config.pop('name')
#         metrics = runner.run_optimized_benchmark(100, 10, config)
#         config_results.append({
#             "name": name,
#             "throughput": metrics["throughput"],
#             "p99_latency": metrics["p99_latency"] * 1000,
#             "avg_batch_size": metrics["avg_batch_size"]
#         })
    
#     print("\n📊 Configuration Summary:")
#     print("Configuration    | Throughput | P99 Latency | Avg Batch")
#     print("-" * 60)
#     for r in config_results:
#         print(f"{r['name']:15s} | {r['throughput']:10.2f} | {r['p99_latency']:11.2f}ms | {r['avg_batch_size']:9.1f}")
    
#     # Final Summary
#     print("\n" + "="*60)
#     print("FINAL SUMMARY")
#     print("="*60)
    
#     print("\n✅ Requirements Check:")
#     print(f"  Throughput improvement: {improvement['throughput_multiplier']:.1f}x (Target: >5x)")
#     print(f"  P99 latency: {optimized_metrics['p99_latency']*1000:.2f}ms (Target: <200ms)")
    
#     if improvement['throughput_multiplier'] > 5 and optimized_metrics['p99_latency']*1000 < 200:
#         print("\n🎉 SUCCESS: All requirements met!")
#     else:
#         print("\n⚠️ WARNING: Some requirements not met")
    
#     print("\n💡 Key Achievements:")
#     print(f"  • {improvement['throughput_multiplier']:.1f}x throughput improvement")
#     print(f"  • {improvement['latency_reduction']:.1f}% latency reduction")
#     print(f"  • {improvement['time_reduction']:.1f}% total time reduction")
#     print(f"  • Average batch size: {optimized_metrics['avg_batch_size']:.1f}")
    
#     print("\n🔧 Optimization Techniques Used:")
#     print("  • Dynamic batching with adaptive timeout")
#     print("  • Amortized model overhead across batches")
#     print("  • Concurrent request processing")
#     print("  • Smart queue management")
#     print("  • Exponential moving average for load detection")

# if __name__ == "__main__":
#     import argparse
    
#     parser = argparse.ArgumentParser(description="Benchmark inference servers")
#     parser.add_argument("--mode", choices=["full", "quick", "baseline", "optimized"], 
#                        default="full", help="Benchmark mode")
#     parser.add_argument("--requests", type=int, default=100, 
#                        help="Number of requests to test")
#     parser.add_argument("--threads", type=int, default=10,
#                        help="Number of concurrent threads")
    
#     args = parser.parse_args()
    
#     runner = BenchmarkRunner()
    
#     if args.mode == "full":
#         run_comprehensive_benchmark()
#     elif args.mode == "quick":
#         print("Running quick comparison...")
#         baseline = runner.run_baseline_benchmark(args.requests)
#         optimized = runner.run_optimized_benchmark(args.requests, args.threads)
#         runner.compare_results(baseline, optimized)
#     elif args.mode == "baseline":
#         runner.run_baseline_benchmark(args.requests)
#     elif args.mode == "optimized":
#         runner.run_optimized_benchmark(args.requests, args.threads)

"""
Benchmark Comparison Script
Compares baseline vs optimized inference server performance
Enhanced for auto-tuning + warmup + priority queue
"""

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