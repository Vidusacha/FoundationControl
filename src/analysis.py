import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import math
import re

@dataclass
class PredictiveAnomaly:
    metric: str
    predicted_value: float
    threshold: float
    estimated_time_to_threshold: float  # in seconds
    description: str

class TelemetryTrendAnalyzer:
    def __init__(self, telemetry_file: Path, health_report_path: Path):
        self.telemetry_file = telemetry_file
        self.health_report_path = health_report_path

    def _parse_telemetry(self) -> List[Dict[str, Any]]:
        events = []
        if not self.telemetry_file.exists():
            return events
        with open(self.telemetry_file, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    events.append(json.loads(line.strip()))
                except json.JSONDecodeError:
                    continue
        return events

    def _parse_health_report(self) -> Dict[str, Any]:
        metrics = {
            "disk_free_gb": 0.0,
            "log_dir_size_mb": 0.0,
            "active_tasks_count": 0
        }
        if not self.health_report_path.exists():
            return metrics

        content = self.health_report_path.read_text(encoding="utf-8")
        disk_match = re.search(r"Free space:\s+([\d\.]+)\s+GB", content)
        if disk_match:
            metrics["disk_free_gb"] = float(disk_match.group(1))

        log_size_match = re.search(r"Log directory size:\s+([\d\.]+)\s+MB", content)
        if log_size_match:
            metrics["log_dir_size_mb"] = float(log_size_match.group(1))

        task_match = re.search(r"Active scheduled tasks:\s+(\d+)", content)
        if task_match:
            metrics["active_tasks_count"] = int(task_match.group(1))

        return metrics

    def analyze_trends(self) -> List[PredictiveAnomaly]:
        anomalies = []
        events = self._parse_telemetry()
        health_metrics = self._parse_health_report()
        
        print(f"DEBUG: Total events: {len(events)}")

        # 1. Error Rate Trend
        error_events = [e for e in events if e["event_type"] == "error"]
        print(f"DEBUG: Error events: {len(error_events)}")
        if len(error_events) >= 2:
            window_size = 10
            time_windows: Dict[int, int] = {}
            for e in error_events:
                window = int(e["timestamp"] // window_size)
                time_windows[window] = time_windows.get(window, 0) + 1
            
            sorted_windows = sorted(time_windows.items())
            if len(sorted_windows) >= 2:
                x_vals = [i for i, _ in enumerate(sorted_windows)]
                y_vals = [count for _, count in sorted_windows]
                
                slope, intercept = self._linear_regression(x_vals, y_vals)
                
                if slope > 0:
                    threshold = 10
                    if y_vals[-1] < threshold:
                        needed = threshold - y_vals[-1]
                        windows_needed = math.ceil(needed / slope)
                        seconds_needed = windows_needed * window_size
                        
                        anomalies.append(PredictiveAnomaly(
                            metric="error_rate",
                            predicted_value=y_vals[-1] + slope * windows_needed,
                            threshold=threshold,
                            estimated_time_to_threshold=seconds_needed,
                            description=f"Error rate is increasing. Predicted {threshold} errors/window in {int(seconds_needed)}s."
                        ))

        # 2. Disk Usage Trend
        disk_events = [e for e in events if e["event_type"] == "disk_usage"]
        print(f"DEBUG: Disk events: {len(disk_events)}")
        if len(disk_events) >= 2:
            t0 = disk_events[0]["timestamp"]
            x_vals = [e["timestamp"] - t0 for e in disk_events]
            y_vals = [e["data"].get("free_gb", 0.0) for e in disk_events]
            print(f"DEBUG: x_vals (relative): {x_vals}")
            print(f"DEBUG: y_vals: {y_vals}")
            
            slope, intercept = self._linear_regression(x_vals, y_vals)
            print(f"DEBUG: slope: {slope}, intercept: {intercept}")
            
            if slope < 0:
                threshold = 5.0
                current_val = y_vals[-1]
                print(f"DEBUG: current_val: {current_val}, threshold: {threshold}, slope: {slope}")
                if current_val > threshold:
                    needed = current_val - threshold
                    seconds_needed = needed / abs(slope)
                    print(f"DEBUG: needed: {needed}, seconds_needed: {seconds_needed}")
                    
                    anomalies.append(PredictiveAnomaly(
                        metric="disk_usage",
                        predicted_value=threshold,
                        threshold=threshold,
                        estimated_time_to_threshold=seconds_needed,
                        description=f"Disk space is decreasing. Predicted to hit {threshold}GB in {int(seconds_needed)}s."
                    ))

        # 3. Log Size Trend
        log_events = [e for e in events if e["event_type"] == "log_size"]
        print(f"DEBUG: Log events: {len(log_events)}")
        if len(log_events) >= 2:
            t0 = log_events[0]["timestamp"]
            x_vals = [e["timestamp"] - t0 for e in log_events]
            y_vals = [e["data"].get("size_mb", 0.0) for e in log_events]
            print(f"DEBUG: x_vals (relative): {x_vals}")
            print(f"DEBUG: y_vals: {y_vals}")
            
            slope, intercept = self._linear_regression(x_vals, y_vals)
            print(f"DEBUG: slope: {slope}, intercept: {intercept}")
            
            if slope > 0:
                threshold = 500.0
                current_val = y_vals[-1]
                if current_val < threshold:
                    needed = threshold - current_val
                    seconds_needed = needed / slope
                    print(f"DEBUG: needed: {needed}, seconds_needed: {seconds_needed}")
                    
                    anomalies.append(PredictiveAnomaly(
                        metric="log_size",
                        predicted_value=threshold,
                        threshold=threshold,
                        estimated_time_to_threshold=seconds_needed,
                        description=f"Log size is growing. Predicted to hit {threshold}MB in {int(seconds_needed)}s."
                    ))

        return anomalies

    def observe_event(self, event_dict: Dict[str, Any]):
        pass

    def check_predictive_anomalies(self) -> List[PredictiveAnomaly]:
        return self.analyze_trends()

    def _linear_regression(self, x: List[float], y: List[float]) -> (float, float):
        n = len(x)
        if n == 0: return 0.0, 0.0
        sum_x = sum(x)
        sum_y = sum(y)
        sum_xx = sum(xi*xi for xi in x)
        sum_xy = sum(xi*yi for xi, yi in zip(x, y))
        
        denominator = (n * sum_xx - sum_x**2)
        if denominator == 0:
            return 0.0, sum_y / n
        
        slope = (n * sum_xy - sum_x * sum_y) / denominator
        intercept = (sum_y - slope * sum_x) / n
        return slope, intercept
