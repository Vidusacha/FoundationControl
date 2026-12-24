import csv
from pathlib import Path
from typing import List, Dict, Any

class AnalysisUtils:
    @staticmethod
    def aggregate_metrics(runs_dir: Path) -> List[Dict[str, Any]]:
        """
        Aggregates all metrics.csv files from all run directories.
        """
        all_metrics = []
        if not runs_dir.exists():
            return []

        # Find all metrics.csv files in subdirectories
        # Pattern: data/runs/<run_id>/metrics/metrics_TIMESTAMP.csv
        for metrics_dir in runs_dir.glob("*/metrics"):
            if metrics_dir.is_dir():
                for csv_file in metrics_dir.glob("metrics_*.csv"):
                    with open(csv_file, 'r', encoding='utf-8') as f:
                        reader = csv.DictReader(f)
                        for row in reader:
                            # Add context about which run this came from if needed, 
                            # but here we just collect all
                            all_metrics.append(row)
        return all_metrics

    @staticmethod
    def analyze_trends(metrics: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Performs statistical analysis on the collected metrics.
        """
        if not metrics:
            return {}

        cpu_vals = []
        rss_vals = []
        vms_vals = []
        read_counts = []
        write_counts = []
        timestamps = []
        ocr_conf_vals = []

        for m in metrics:
            try:
                timestamps.append(m["timestamp"])
                cpu_vals.append(float(m["cpu_percent"]))
                rss_vals.append(float(m["memory_rss_mb"]))
                vms_vals.append(float(m["memory_vms_mb"]))
                read_counts.append(int(m["disk_read_count"]))
                write_counts.append(int(m["disk_write_count"]))
                if "ocr_confidence" in m:
                    ocr_conf_vals.append(float(m["ocr_confidence"]))
            except (KeyError, ValueError):
                continue

        if not cpu_vals:
            return {}

        # Simple trend analysis: check if the last 20% of samples are higher than the first 20%
        def check_trend(vals: List[float]) -> str:
            if len(vals) < 10:
                return "insufficient_data"
            split = max(1, len(vals) // 5)
            first_avg = sum(vals[:split]) / split
            last_avg = sum(vals[-split:]) / split
            if last_avg > first_avg * 1.2:
                return "increasing"
            elif last_avg < first_avg * 0.8:
                return "decreasing"
            else:
                return "stable"

        analysis = {
            "count": len(cpu_vals),
            "cpu": {
                "avg": sum(cpu_vals) / len(cpu_vals),
                "max": max(cpu_vals),
                "trend": check_trend(cpu_vals)
            },
            "memory_rss": {
                "avg": sum(rss_vals) / len(rss_vals),
                "max": max(rss_vals),
                "trend": check_trend(rss_vals)
            },
            "memory_vms": {
                "avg": sum(vms_vals) / len(vms_vals),
                "max": max(vms_vals),
                "trend": check_trend(vms_vals)
            },
            "disk_io": {
                "avg_read": sum(read_counts) / len(read_counts),
                "avg_write": sum(write_counts) / len(write_counts)
            }
        }

        if ocr_conf_vals:
            analysis["ocr_confidence"] = {
                "avg": sum(ocr_conf_vals) / len(ocr_conf_vals),
                "max": max(ocr_conf_vals),
                "trend": check_trend(ocr_conf_vals)
            }

        return analysis
