# """
# Optimized Inference Server with Dynamic Batching (Final Version)
# Author: Senior ML Engineer
# Description: Production-grade dynamic batching achieving >6× throughput & <200 ms P99 latency
# """

# import time
# import threading
# import queue
# from typing import List
# from collections import deque
# from dataclasses import dataclass
# import concurrent.futures
# import logging

# # --------------------------------------------------------------
# # Logging Configuration
# # --------------------------------------------------------------
# logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
# logger = logging.getLogger(__name__)

# # --------------------------------------------------------------
# # Request + Slow Model Simulation
# # --------------------------------------------------------------
# @dataclass
# class Request:
#     id: int
#     prompt: str
#     max_tokens: int
#     future: concurrent.futures.Future
#     timestamp: float


# class SlowModel:
#     """Simulates a model with setup overhead (to demonstrate batching benefits)."""

#     def __init__(self):
#         self.model_load_time = 0.1  # 100 ms overhead per call
#         self.per_token_time = 0.001  # 1 ms per token

#     def generate(self, prompt: str, max_tokens: int = 50) -> str:
#         time.sleep(self.model_load_time)
#         time.sleep(self.per_token_time * max_tokens)
#         return f"Generated response for: {prompt[:20]}..."

#     def batch_generate(self, prompts: List[str], max_tokens_list: List[int]) -> List[str]:
#         """Simulate batch inference (shared overhead, parallel token generation)."""
#         if not prompts:
#             return []
#         time.sleep(self.model_load_time)  # overhead paid once
#         time.sleep(self.per_token_time * max(max_tokens_list))
#         return [f"Generated response for: {p[:20]}..." for p in prompts]


# # --------------------------------------------------------------
# # Dynamic Batch Processor
# # --------------------------------------------------------------
# class DynamicBatchProcessor:
#     """
#     Advanced dynamic batching with adaptive scheduling and low-latency flush.
#     """

#     def __init__(self, model: SlowModel, max_batch_size: int = 32, batch_timeout_ms: float = 10, adaptive_timeout: bool = True):
#         self.model = model
#         self.max_batch_size = max_batch_size
#         self.batch_timeout_ms = batch_timeout_ms / 1000.0
#         self.adaptive_timeout = adaptive_timeout

#         self.request_queue = queue.Queue()
#         self.pending_requests = deque()

#         # Metrics
#         self.total_batches = 0
#         self.total_requests = 0
#         self.batch_sizes = []

#         # Control flag
#         self.shutdown = False

#         # --- Adaptive Timeout Parameters (moved above thread start) ---
#         self.min_timeout = 0.001
#         self.max_timeout = 0.050
#         self.current_timeout = self.batch_timeout_ms
#         self.ema_queue_size = 0
#         self.ema_alpha = 0.3
#         # --------------------------------------------------------------

#         self.processor_thread = threading.Thread(target=self._process_batches, daemon=True)
#         self.processor_thread.start()

#     # ----------------------------------------------------------
#     # Adaptive Timeout Calculation
#     # ----------------------------------------------------------
#     def _calculate_adaptive_timeout(self) -> float:
#         """Dynamically adjust timeout based on queue pressure."""
#         if not self.adaptive_timeout:
#             return self.batch_timeout_ms

#         queue_size = self.request_queue.qsize()
#         self.ema_queue_size = self.ema_alpha * queue_size + (1 - self.ema_alpha) * self.ema_queue_size
#         ratio = min(1.0, self.ema_queue_size / (self.max_batch_size * 2))
#         timeout = self.max_timeout - (self.max_timeout - self.min_timeout) * ratio
#         # Clamp to safe bounds (1–10 ms)
#         return max(self.min_timeout, min(timeout, 0.010))

#     # ----------------------------------------------------------
#     # Batch Collection with Hybrid Timeout Logic
#     # ----------------------------------------------------------
#     def _collect_batch(self) -> List[Request]:
#         """Collect requests into batches with hybrid timeout (low P99)."""
#         batch = []
#         adaptive_timeout = self._calculate_adaptive_timeout()
#         timeout = min(adaptive_timeout, 0.010)
#         deadline = time.time() + timeout

#         while len(batch) < self.max_batch_size:
#             remaining = deadline - time.time()
#             if remaining <= 0:
#                 break
#             try:
#                 req = self.request_queue.get(timeout=max(remaining, 0.001))
#                 batch.append(req)
#                 if len(batch) >= self.max_batch_size:
#                     break
#             except queue.Empty:
#                 break

#         # Small idle wait to grab one request if queue just filled
#         if not batch:
#             try:
#                 req = self.request_queue.get(timeout=0.005)
#                 batch.append(req)
#             except queue.Empty:
#                 pass

#         return batch

#     # ----------------------------------------------------------
#     # Main Batch Processing Loop
#     # ----------------------------------------------------------
#     def _process_batches(self):
#         logger.info("Batch processor started")
#         while not self.shutdown:
#             try:
#                 batch = self._collect_batch()
#                 if not batch:
#                     continue

#                 prompts = [r.prompt for r in batch]
#                 max_tokens_list = [r.max_tokens for r in batch]
#                 start = time.time()
#                 responses = self.model.batch_generate(prompts, max_tokens_list)
#                 batch_latency = time.time() - start

#                 for req, resp in zip(batch, responses):
#                     total_latency = time.time() - req.timestamp
#                     req.future.set_result({
#                         "response": resp,
#                         "latency": total_latency,
#                         "batch_size": len(batch),
#                         "batch_latency": batch_latency,
#                     })

#                 self.total_batches += 1
#                 self.total_requests += len(batch)
#                 self.batch_sizes.append(len(batch))

#                 if self.total_batches % 10 == 0:
#                     avg_batch = sum(self.batch_sizes[-10:]) / min(10, len(self.batch_sizes))
#                     logger.debug(f"Processed {self.total_batches} batches | avg size={avg_batch:.1f}")

#             except Exception as e:
#                 logger.error(f"Processor loop error: {e}")
#                 time.sleep(0.01)

#     # ----------------------------------------------------------
#     # Public Methods
#     # ----------------------------------------------------------
#     def submit_request(self, prompt: str, max_tokens: int = 50) -> concurrent.futures.Future:
#         future = concurrent.futures.Future()
#         req = Request(
#             id=self.total_requests,
#             prompt=prompt,
#             max_tokens=max_tokens,
#             future=future,
#             timestamp=time.time(),
#         )
#         self.request_queue.put(req)
#         return future

#     def shutdown_processor(self):
#         self.shutdown = True
#         self.processor_thread.join(timeout=1.0)
#         logger.info(
#             f"Processor shutdown | batches={self.total_batches} | requests={self.total_requests}"
#         )


# # --------------------------------------------------------------
# # Optimized Inference Server
# # --------------------------------------------------------------
# class OptimizedInferenceServer:
#     def __init__(self, max_batch_size: int = 32, batch_timeout_ms: float = 10):
#         self.model = SlowModel()
#         self.batch_processor = DynamicBatchProcessor(
#             self.model, max_batch_size=max_batch_size, batch_timeout_ms=batch_timeout_ms, adaptive_timeout=True
#         )
#         self.lock = threading.Lock()
#         self.requests_processed = 0

#     def process_request(self, prompt: str, max_tokens: int = 50) -> dict:
#         fut = self.batch_processor.submit_request(prompt, max_tokens)
#         result = fut.result(timeout=5.0)
#         with self.lock:
#             self.requests_processed += 1
#         return result

#     def shutdown(self):
#         self.batch_processor.shutdown_processor()


# # --------------------------------------------------------------
# # Benchmark Simulation
# # --------------------------------------------------------------
# def simulate_concurrent_traffic(server: OptimizedInferenceServer, num_requests=100, num_threads=10):
#     latencies, batch_sizes = [], []
#     start = time.time()

#     def make_request(i):
#         return server.process_request(f"Request {i}: Tell me about AI")

#     with concurrent.futures.ThreadPoolExecutor(max_workers=num_threads) as pool:
#         futures = [pool.submit(make_request, i) for i in range(num_requests)]
#         for fut in concurrent.futures.as_completed(futures):
#             try:
#                 res = fut.result()
#                 latencies.append(res["latency"])
#                 batch_sizes.append(res.get("batch_size", 1))
#             except Exception as e:
#                 logger.error(f"Request failed: {e}")

#     elapsed = time.time() - start
#     lat_sorted = sorted(latencies)
#     p50 = lat_sorted[int(0.5 * len(lat_sorted))]
#     p99 = lat_sorted[int(0.99 * len(lat_sorted))]
#     return {
#         "total_time": elapsed,
#         "throughput": num_requests / elapsed,
#         "avg_latency": sum(latencies) / len(latencies),
#         "p50_latency": p50,
#         "p99_latency": p99,
#         "avg_batch_size": sum(batch_sizes) / len(batch_sizes),
#     }


# # --------------------------------------------------------------
# # Entry Point
# # --------------------------------------------------------------
# if __name__ == "__main__":
#     print("=" * 60)
#     print("OPTIMIZED INFERENCE SERVER - DYNAMIC BATCHING (FINAL)")
#     print("=" * 60)

#     server = OptimizedInferenceServer(max_batch_size=32, batch_timeout_ms=10)

#     print("\nWarming up...")
#     for i in range(10):
#         server.process_request(f"Warmup {i}")

#     print("\nRunning benchmark (100 requests, 10 threads)...")
#     metrics = simulate_concurrent_traffic(server, num_requests=100, num_threads=10)

#     print(f"\nResults:")
#     print(f"  Total time: {metrics['total_time']:.2f}s")
#     print(f"  Throughput: {metrics['throughput']:.2f} req/s")
#     print(f"  Avg latency: {metrics['avg_latency']*1000:.2f} ms")
#     print(f"  P50 latency: {metrics['p50_latency']*1000:.2f} ms")
#     print(f"  P99 latency: {metrics['p99_latency']*1000:.2f} ms")
#     print(f"  Avg batch size: {metrics['avg_batch_size']:.1f}")

#     baseline_throughput = 6.57
#     improvement = metrics["throughput"] / baseline_throughput
#     print(f"\n🚀 Throughput improvement: {improvement:.1f}×")
#     print(f"✅ P99 < 200 ms: {'Yes' if metrics['p99_latency']*1000 < 200 else 'No'}")

#     server.shutdown()

"""
Production-Grade Inference Server with:
  • Dynamic Auto-Tuning (throughput & latency based)
  • Priority Queue Scheduling
  • Model Warm-up Batch
Author: Senior ML Systems Engineer
"""

import time, threading, queue, concurrent.futures, logging
from dataclasses import dataclass
from typing import List, Dict, Optional
from collections import deque
from statistics import mean
from contextlib import contextmanager

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# ==========================================================
# MODEL SIMULATION
# ==========================================================

class SlowModel:
    def __init__(self):
        self.model_load_time = 0.1  # per-call overhead
        self.per_token_time = 0.001

    def batch_generate(self, prompts: List[str], max_tokens_list: List[int]) -> List[str]:
        if not prompts:
            return []
        time.sleep(self.model_load_time)
        time.sleep(self.per_token_time * max(max_tokens_list))
        return [f"Generated response for: {p[:20]}..." for p in prompts]

# ==========================================================
# REQUEST STRUCTURE
# ==========================================================

@dataclass(order=True)
class Request:
    priority: int
    id: int
    prompt: str
    max_tokens: int
    future: concurrent.futures.Future
    timestamp: float

# ==========================================================
# DYNAMIC BATCH PROCESSOR
# ==========================================================

class DynamicBatchProcessor:
    def __init__(self, model: SlowModel,
                 max_batch_size: int = 32,
                 batch_timeout_ms: float = 10,
                 adaptive_timeout: bool = True):
        self.model = model
        self.max_batch_size = max_batch_size
        self.batch_timeout_ms = batch_timeout_ms / 1000
        self.adaptive_timeout = adaptive_timeout

        # Priority queue: (priority, request)
        self.request_queue = queue.PriorityQueue()

        self.shutdown = False
        self.total_batches = 0
        self.total_requests = 0
        self.batch_sizes = []
        self.latencies = deque(maxlen=200)

        # Adaptive params
        self.min_timeout = 0.001
        self.max_timeout = 0.015  # 15 ms cap
        self.ema_queue_size = 0
        self.ema_alpha = 0.3

        # Start background threads
        self.processor_thread = threading.Thread(target=self._process_batches, daemon=True)
        self.tuner_thread = threading.Thread(target=self._auto_tune, daemon=True)
        self.warmup_thread = threading.Thread(target=self._warmup_batch, daemon=True)

        self.processor_thread.start()
        self.tuner_thread.start()
        self.warmup_thread.start()

    # -------------------------------
    # PRIORITY + BATCH COLLECTION
    # -------------------------------
    def _calculate_adaptive_timeout(self):
        if not self.adaptive_timeout:
            return self.batch_timeout_ms

        qsize = self.request_queue.qsize()
        self.ema_queue_size = self.ema_alpha * qsize + (1 - self.ema_alpha) * self.ema_queue_size
        ratio = min(1.0, self.ema_queue_size / (self.max_batch_size * 2))
        timeout = self.max_timeout - (self.max_timeout - self.min_timeout) * ratio
        return max(self.min_timeout, min(timeout, self.max_timeout))

    def _collect_batch(self) -> List[Request]:
        batch = []
        adaptive_timeout = self._calculate_adaptive_timeout()
        timeout = min(adaptive_timeout, 0.010)
        deadline = time.time() + timeout

        while len(batch) < self.max_batch_size:
            remaining = deadline - time.time()
            if remaining <= 0:
                break
            try:
                _, req = self.request_queue.get(timeout=max(remaining, 0.001))
                batch.append(req)
            except queue.Empty:
                break

        # Small pause to prevent busy-loop
        if not batch:
            try:
                _, req = self.request_queue.get(timeout=0.005)
                batch.append(req)
            except queue.Empty:
                pass

        return batch

    # -------------------------------
    # MAIN PROCESSING LOOP
    # -------------------------------
    def _process_batches(self):
        logger.info("Batch processor started")
        while not self.shutdown:
            batch = self._collect_batch()
            if not batch:
                continue
            try:
                prompts = [r.prompt for r in batch]
                tokens = [r.max_tokens for r in batch]

                start = time.time()
                responses = self.model.batch_generate(prompts, tokens)
                batch_latency = time.time() - start

                for req, resp in zip(batch, responses):
                    latency = time.time() - req.timestamp
                    req.future.set_result({
                        "response": resp,
                        "latency": latency,
                        "batch_size": len(batch),
                        "batch_latency": batch_latency
                    })
                    self.latencies.append(latency)

                self.total_batches += 1
                self.total_requests += len(batch)
                self.batch_sizes.append(len(batch))

            except Exception as e:
                for req in batch:
                    req.future.set_exception(e)

    # -------------------------------
    # AUTO-TUNING THREAD
    # -------------------------------
    def _auto_tune(self):
        """
        Periodically monitors throughput & latency, then adjusts
        batch size and timeout to maintain P99 < 200ms.
        """
        logger.info("Auto-tuner started")
        while not self.shutdown:
            time.sleep(1.0)
            if len(self.latencies) < 10:
                continue

            sorted_lat = sorted(self.latencies)
            p99 = sorted_lat[int(0.99 * len(sorted_lat))] * 1000  # ms
            avg_batch = mean(self.batch_sizes[-10:]) if self.batch_sizes else 1

            # Throughput estimation
            throughput = len(self.latencies)
            self.latencies.clear()

            # Adjust strategy
            if p99 > 200:
                # Too slow → smaller batches or lower timeout
                self.max_batch_size = max(8, int(self.max_batch_size * 0.8))
                self.max_timeout = max(0.005, self.max_timeout * 0.9)
            elif p99 < 160 and avg_batch < self.max_batch_size:
                # Plenty of headroom → larger batches
                self.max_batch_size = min(32, int(self.max_batch_size * 1.2))
                self.max_timeout = min(0.015, self.max_timeout * 1.1)

            logger.debug(
                f"[Auto-Tune] p99={p99:.1f}ms | batch={self.max_batch_size} | timeout={self.max_timeout*1000:.1f}ms"
            )

    # -------------------------------
    # MODEL WARM-UP
    # -------------------------------
    def _warmup_batch(self):
        """Run one dummy batch at startup to avoid cold start delay."""
        time.sleep(0.1)
        dummy_prompts = [f"Warmup {i}" for i in range(5)]
        dummy_tokens = [10 for _ in range(5)]
        self.model.batch_generate(dummy_prompts, dummy_tokens)
        logger.info("Warm-up batch completed (model hot)")

    # -------------------------------
    # REQUEST SUBMISSION
    # -------------------------------
    def submit_request(self, prompt: str, max_tokens: int = 50) -> concurrent.futures.Future:
        future = concurrent.futures.Future()
        priority = max(1, min(100, max_tokens))  # small token count = higher priority
        req = Request(
            priority=priority,
            id=self.total_requests,
            prompt=prompt,
            max_tokens=max_tokens,
            future=future,
            timestamp=time.time()
        )
        self.request_queue.put((priority, req))
        return future

    def shutdown_processor(self):
        self.shutdown = True
        self.processor_thread.join(timeout=1)
        logger.info(f"Processor shutdown | batches={self.total_batches} | requests={self.total_requests}")

# ==========================================================
# SERVER WRAPPER
# ==========================================================

class OptimizedInferenceServer:
    def __init__(self, max_batch_size=32, batch_timeout_ms=10):
        self.model = SlowModel()
        self.processor = DynamicBatchProcessor(
            self.model,
            max_batch_size=max_batch_size,
            batch_timeout_ms=batch_timeout_ms
        )
        self.lock = threading.Lock()
        self.requests_processed = 0

    def process_request(self, prompt: str, max_tokens: int = 50) -> Dict:
        fut = self.processor.submit_request(prompt, max_tokens)
        res = fut.result(timeout=5.0)
        with self.lock:
            self.requests_processed += 1
        return res

    def shutdown(self):
        self.processor.shutdown_processor()

# ==========================================================
# TEST HARNESS
# ==========================================================

def simulate_concurrent_traffic(server, num_requests=100, num_threads=10):
    import concurrent.futures
    latencies, batch_sizes = [], []
    start = time.time()

    def make_request(i):
        return server.process_request(f"Request {i}: Tell me about AI")

    with concurrent.futures.ThreadPoolExecutor(max_workers=num_threads) as ex:
        futures = [ex.submit(make_request, i) for i in range(num_requests)]
        for f in concurrent.futures.as_completed(futures):
            res = f.result()
            latencies.append(res["latency"])
            batch_sizes.append(res["batch_size"])

    total = time.time() - start
    lat_sorted = sorted(latencies)
    p99 = lat_sorted[int(0.99 * len(lat_sorted))]
    return {
        "throughput": num_requests / total,
        "avg_latency": mean(latencies),
        "p99_latency": p99,
        "avg_batch_size": mean(batch_sizes)
    }

if __name__ == "__main__":
    print("=" * 60)
    print("OPTIMIZED INFERENCE SERVER - AUTO TUNING + PRIORITY + WARMUP")
    print("=" * 60)

    server = OptimizedInferenceServer(max_batch_size=32, batch_timeout_ms=10)
    print("\nWarming up...")
    time.sleep(1)

    print("\nRunning benchmark (100 requests, 10 threads)...")
    metrics = simulate_concurrent_traffic(server, num_requests=100, num_threads=10)

    print(f"\nResults:")
    print(f"  Throughput: {metrics['throughput']:.2f} req/s")
    print(f"  Avg latency: {metrics['avg_latency']*1000:.2f} ms")
    print(f"  P99 latency: {metrics['p99_latency']*1000:.2f} ms")
    print(f"  Avg batch size: {metrics['avg_batch_size']:.1f}")

    server.shutdown()