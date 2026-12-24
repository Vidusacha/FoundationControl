import unittest
import time
import threading
import psutil
import os
import shutil
from pathlib import Path
from unittest.mock import MagicMock, patch
from src.self_healing_engine import SelfHealingEngine

class TestRecoveryPerformance(unittest.TestCase):
    def setUp(self):
        self.test_dir = Path("tests/test_data")
        self.test_dir.mkdir(parents=True, exist_ok=True)
        
        self.config = {
            "telemetry": {
                "enabled": True,
                "file": str(self.test_dir / "telemetry.jsonl"),
                "alerting": {"enabled": False}
            },
            "capture": {
                "out_dir": str(self.test_dir / "runs")
            },
            "logging": {
                "dir": str(self.test_dir / "logs")
            },
            "hardening": {
                "cleanup": {
                    "retention_days": 7,
                    "max_runs_count": 5
                }
            }
        }
        (self.test_dir / "logs").mkdir(exist_ok=True)
        (self.test_dir / "runs").mkdir(exist_ok=True)

    def tearDown(self):
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir)

    def test_adaptive_telemetry_and_performance(self):
        """
        Stress test: Inject anomalies and measure overhead + adaptive telemetry.
        """
        engine = SelfHealingEngine(self.config)
        
        # Mock components to avoid real network/IO issues in test
        engine.health_monitor = MagicMock()
        engine.auditor = MagicMock()
        engine.orchestrator = MagicMock()
        engine.telemetry_client = MagicMock()
        engine.telemetry_client.sampling_rate = 1
        engine.telemetry_client.emit = MagicMock()
        
        # Initial state
        engine.consecutive_healthy_cycles = 0
        
        # 1. Test Stable State (High frequency -> Low frequency)
        engine.health_monitor.check_all.return_value = {"status": "healthy"}
        
        for _ in range(10):
            engine.run_health_cycle()
            
        # After 10 healthy cycles, sampling rate should have increased
        self.assertGreater(engine.telemetry_client.sampling_rate, 1)
        self.assertEqual(engine.telemetry_client.sampling_rate, 6)
        # Wait, my logic was:
        # if consecutive > 5: new_rate = min(20, current + 1)
        # In 10 cycles: 
        # cycle 1-5: rate 1, consecutive 1-5
        # cycle 6: consecutive 6, rate 2
        # cycle 7: consecutive 7, rate 3
        # cycle 8: consecutive 8, rate 4
        # cycle 9: consecutive 9, rate 5
        # cycle 10: consecutive 10, rate 6
        # Let's check my implementation in src/self_healing_engine.py
        # if self.consecutive_healthy_cycles > 5:
        #     new_rate = min(20, self.telemetry_client.sampling_rate + 1)
        #     self.telemetry_client.sampling_rate = new_rate

        # 2. Test Unstable State (Low frequency -> High frequency)
        engine.health_monitor.check_all.return_value = {"status": "unhealthy"}
        engine.run_health_cycle()
        
        self.assertEqual(engine.telemetry_client.sampling_rate, 1)
        self.assertEqual(engine.consecutive_healthy_cycles, 0)
        
        # Verify telemetry emitted on recovery start
        engine.telemetry_client.emit.assert_any_call("recovery_started", data={"reason": "unhealthy_status", "audit_report": unittest.mock.ANY})

        # 3. Measure Overhead (using actual psutil on a real instance with minimal mocks)
        # We'll create a real engine but mock the heavy parts.
        real_engine = SelfHealingEngine(self.config)
        real_engine.health_monitor = MagicMock()
        real_engine.auditor = MagicMock()
        real_engine.orchestrator = MagicMock()
        # We want to use the real telemetry_client to see if emit works
        # but we don't want it to hit the network
        
        process = psutil.Process(os.getpid())
        
        # Measure Baseline
        baseline_cpu = process.cpu_percent(interval=0.1)
        baseline_mem = process.memory_info().rss
        
        # Simulate anomaly
        real_engine.health_monitor.check_all.return_value = {"status": "unhealthy"}
        real_engine.orchestrator.orchestrate.return_value = ["reboot_service"]
        
        start_time = time.time()
        for _ in range(5):
            real_engine.run_health_cycle()
        duration = time.time() - start_time
        
        # Measure during activity
        active_cpu = process.cpu_percent(interval=0.1)
        active_mem = process.memory_info().rss
        
        print(f"\nPerformance Results:")
        print(f"Baseline CPU: {baseline_cpu}%, Mem: {baseline_mem / 1024 / 1024:.2f} MB")
        print(f"Active CPU: {active_cpu}%, Mem: {active_mem / 1024 / 1024:.2f} MB")
        print(f"Execution time for 5 cycles: {duration:.4f}s")

        # Assertions to ensure it doesn't blow up
        self.assertLess(active_mem, baseline_mem * 2, "Memory usage increased too much")
        self.assertLess(duration, 5.0, "Recovery cycles taking too long")

if __name__ == "__main__":
    unittest.main()
