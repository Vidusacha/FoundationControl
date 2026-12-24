"""Unified system audit tool."""
import logging
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from .config import load_config, resolve_path
from .monitor import Monitor
from .scheduler_manager import SchedulerManager
from .analysis import TelemetryTrendAnalyzer


class Auditor:
    """Aggregates system status and generates health reports."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger("Auditor")

        # Initialize components with config-resolved paths
        runs_dir = resolve_path(config.get("capture", {}).get("out_dir", "data/runs"))
        logs_dir = resolve_path(config.get("logging", {}).get("dir", "data/logs"))
        self.monitor = Monitor(runs_dir=str(runs_dir), logs_dir=str(logs_dir))

        self.scheduler = SchedulerManager(config)
        self.telemetry_file = resolve_path(config.get("telemetry", {}).get("file", "data/telemetry.jsonl"))
        self.trend_analyzer: Optional[TelemetryTrendAnalyzer] = None

    def get_system_health(self) -> Dict[str, Any]:
        """Collects metrics from all modules."""
        report_data = {
            "monitor": {},
            "cleanup": {},
            "scheduler": {},
            "disk_usage": {}
        }

        # 1. Monitor Data
        runs_dir = resolve_path(self.config.get("capture", {}).get("out_dir", "data/runs"))
        if runs_dir.exists():
            run_ids = [d.name for d in runs_dir.iterdir() if d.is_dir()]
            if run_ids:
                summary = {}
                for rid in run_ids:
                    try:
                        status = self.monitor.analyze_run(rid)
                        summary[status] = summary.get(status, 0) + 1
                    except Exception as e:
                        self.logger.error(f"Failed to analyze run {rid}: {e}")
                        summary["Error analyzing"] = summary.get("Error analyzing", 0) + 1

                report_data["monitor"]["runs"] = summary
                report_data["monitor"]["total_runs"] = len(run_ids)
            else:
                report_data["monitor"]["total_runs"] = 0
        else:
            report_data["monitor"]["total_runs"] = 0

        # 2. Cleanup/Storage Data (Directory stats)
        log_dir = resolve_path(self.config.get("logging", {}).get("dir", "data/logs"))
        if log_dir.exists():
            log_files = list(log_dir.glob("*.log*"))
            report_data["cleanup"]["log_files_count"] = len(log_files)
            report_data["cleanup"]["log_dir_size_mb"] = self._get_dir_size(log_dir)
        else:
            report_data["cleanup"]["log_files_count"] = 0
            report_data["cleanup"]["log_dir_size_mb"] = 0

        # 3. Scheduler Data
        try:
            tasks = self.scheduler.list_tasks()
            report_data["scheduler"]["active_tasks_count"] = len(tasks)
            report_data["scheduler"]["tasks"] = tasks
        except Exception as e:
            self.logger.error(f"Failed to list scheduler tasks: {e}")
            report_data["scheduler"]["active_tasks_count"] = 0
            report_data["scheduler"]["tasks"] = []

        # 4. Disk Usage
        report_data["disk_usage"]["root_free_gb"] = self._get_free_space(".")

        # 5. Predictive Anomalies
        report_data["predictive_anomalies"] = []
        if self.trend_analyzer:
            try:
                anomalies = self.trend_analyzer.analyze_trends()
                report_data["predictive_anomalies"] = [
                    {"metric": a.metric, "description": a.description, "estimated_time": a.estimated_time_to_threshold}
                    for a in anomalies
                ]
            except Exception as e:
                self.logger.error(f"Failed to analyze trends: {e}")

        return report_data

    def _get_dir_size(self, path: Path) -> float:
        """Calculates directory size in MB."""
        total = 0
        try:
            for entry in path.rglob("*"):
                if entry.is_file():
                    total += entry.stat().st_size
        except Exception as e:
            self.logger.error(f"Failed to get dir size for {path}: {e}")
        return round(total / (1024 * 1024), 2)

    def _get_free_space(self, path: str) -> float:
        """Returns free space in GB."""
        try:
            total, used, free = shutil.disk_usage(path)
            return round(free / (1024**3), 2)
        except Exception as e:
            self.logger.error(f"Failed to get disk usage for {path}: {e}")
            return 0.0

    def generate_markdown_report(self, data: Dict[str, Any]) -> str:
        """Converts health data to a Markdown string."""
        lines = ["# System Health Report", ""]

        lines.append("## Monitor Status")
        if "runs" in data["monitor"]:
            lines.append(f"- Total runs analyzed: {data['monitor']['total_runs']}")
            for status, count in data["monitor"]["runs"].items():
                lines.append(f"  - {status}: {count}")
        else:
            lines.append("- No runs found.")
        lines.append("")

        lines.append("## Cleanup & Storage")
        if "log_files_count" in data["cleanup"]:
            lines.append(f"- Log files: {data['cleanup']['log_files_count']}")
            lines.append(f"- Log directory size: {data['cleanup']['log_dir_size_mb']} MB")
        lines.append("")

        lines.append("## Scheduler")
        lines.append(f"- Active scheduled tasks: {data['scheduler']['active_tasks_count']}")
        if data["scheduler"]["active_tasks_count"] > 0:
            lines.append("### Task List")
            for task in data["scheduler"]["tasks"]:
                lines.append(f"- {task}")
        lines.append("")

        lines.append("## Disk Usage")
        lines.append(f"- Free space: {data['disk_usage']['root_free_gb']} GB")
        lines.append("")

        lines.append("## Predictive Alerts")
        if "predictive_anomalies" in data and data["predictive_anomalies"]:
            for anomaly in data["predictive_anomalies"]:
                lines.append(f"- **{anomaly['metric']}**: {anomaly['description']}")
        else:
            lines.append("- No predictive anomalies detected.")
        lines.append("")

        return "\n".join(lines)

    def run_audit(self, output_path: Path):
        """Executes audit and saves report."""
        # Initialize trend analyzer with the output path
        self.trend_analyzer = TelemetryTrendAnalyzer(self.telemetry_file, output_path)
        data = self.get_system_health()
        report = self.generate_markdown_report(data)
        
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(report, encoding="utf-8")
        self.logger.info(f"Report generated at {output_path}")


def main():
    import argparse
    parser = argparse.ArgumentParser(description="System Auditor CLI")
    parser.add_argument("--config", default=None, help="Path to config.json")
    parser.add_argument("--output", default="data/reports/health_report.md", help="Output report path")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO)
    config = load_config(args.config)
    
    auditor = Auditor(config)
    output_path = Path(args.output)
    auditor.run_audit(output_path)
    print(f"Audit completed. Report: {output_path}")


if __name__ == "__main__":
    main()
