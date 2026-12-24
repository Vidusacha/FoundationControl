import psutil
import os
import time
import csv
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

class PerformanceProfiler:
    """
    Collects system metrics (CPU, Memory, Disk IO) periodically.
    """
    def __init__(self, output_dir: Path, interval: float = 5.0):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.interval = interval
        self.process = psutil.Process(os.getpid())
        self.is_running = False
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self.metrics_file = self.output_dir / f"metrics_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        self.headers = ["timestamp", "cpu_percent", "memory_rss_mb", "memory_vms_mb", "disk_read_count", "disk_write_count"]
        
        # Initialize CSV file
        with open(self.metrics_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(self.headers)

    def _get_metrics(self) -> Dict[str, Any]:
        try:
            with self.process.oneshot():
                cpu_percent = self.process.cpu_percent()
                mem_info = self.process.memory_info()
                disk_io = self.process.io_counters()
                
            return {
                "timestamp": datetime.now().isoformat(),
                "cpu_percent": cpu_percent,
                "memory_rss_mb": mem_info.rss / (1024 * 1024),
                "memory_vms_mb": mem_info.vms / (1024 * 1024),
                "disk_read_count": disk_io.read_count,
                "disk_write_count": disk_io.write_count,
            }
        except Exception as e:
            print(f"Error collecting metrics: {e}")
            return {}

    def _run(self):
        while not self._stop_event.is_set():
            metrics = self._get_metrics()
            if metrics:
                with open(self.metrics_file, 'a', newline='') as f:
                    writer = csv.DictWriter(f, fieldnames=self.headers)
                    writer.writerow(metrics)
            time.sleep(self.interval)

    def start(self):
        if not self.is_running:
            self._stop_event.clear()
            self._thread = threading.Thread(target=self._run, daemon=True)
            self._thread.start()
            self.is_running = True
            print(f"Profiler started. Writing to {self.metrics_file}")

    def stop(self):
        if self.is_running:
            self._stop_event.set()
            if self._thread:
                self._thread.join(timeout=5)
            self.is_running = False
            print("Profiler stopped.")

    def collect_once(self) -> Optional[Dict[str, Any]]:
        metrics = self._get_metrics()
        if metrics:
            with open(self.metrics_file, 'a', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=self.headers)
                writer.writerow(metrics)
            return metrics
        return None

    def get_report_path(self) -> Path:
        return self.metrics_file

    def summary(self) -> str:
        """Returns a summary of collected metrics."""
        if not self.metrics_file.exists():
            return "No metrics collected."
        
        rows = []
        with open(self.metrics_file, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                rows.append(row)
        
        if not rows:
            return "No metrics collected."

        cpu_vals = [float(r["cpu_percent"]) for r in rows]
        mem_rss_vals = [float(r["memory_rss_mb"]) for r in rows]
        
        summary = (
            f"Performance Profiling Summary:\n"
            f"- Samples: {len(rows)}\n"
            f"- Avg CPU: {sum(cpu_vals)/len(cpu_vals):.2f}%\n"
            f"- Max CPU: {max(cpu_vals):.2f}%\n"
            f"- Avg Memory (RSS): {sum(mem_rss_vals)/len(mem_rss_vals):.2f} MB\n"
            f"- Max Memory (RSS): {max(mem_rss_vals):.2f} MB\n"
            f"- Metrics File: {self.metrics_file}"
        )
        return summary
