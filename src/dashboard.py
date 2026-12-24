import json
import time
from pathlib import Path
from typing import List, Dict, Any

from rich.live import Live
from rich.table import Table
from rich.console import Console
from rich.panel import Panel
from rich.layout import Layout
from rich.text import Text

class TelemetryDashboard:
    def __init__(self, telemetry_file: Path):
        self.telemetry_file = telemetry_file
        self.console = Console()
        self.events: List[Dict[str, Any]] = []
        self.stats = {
            "run_started": 0,
            "run_finished": 0,
            "step_started": 0,
            "click_performed": 0,
            "errors": 0,
            "perf_metrics": [],
        }
        self.last_event_time = time.time()
        self.error_logs: List[str] = []

    def update(self):
        if not self.telemetry_file.exists():
            return

        self.events = []
        self.stats = {
            "run_started": 0,
            "run_finished": 0,
            "step_started": 0,
            "click_performed": 0,
            "errors": 0,
            "perf_metrics": [],
        }
        self.error_logs = []
        
        with open(self.telemetry_file, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    event = json.loads(line)
                    self.events.append(event)
                    etype = event["event_type"]
                    if etype == "perf_metric":
                        self.stats["perf_metrics"].append(event)
                    elif etype in self.stats:
                        self.stats[etype] += 1
                    elif "error" in etype or "failed" in etype:
                        self.stats["errors"] += 1
                    
                    if "error" in etype or "failed" in etype:
                        self.error_logs.append(f"[{event['timestamp']}] {etype}: {event['data']}")
                        if len(self.error_logs) > 10:
                            self.error_logs.pop(0)
                except Exception:
                    continue

    def make_layout(self) -> Layout:
        layout = Layout()
        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="body", ratio=1),
            Layout(name="footer", size=3),
        )
        layout["body"].split_row(
            Layout(name="left", ratio=1),
            Layout(name="logs", ratio=2),
        )
        layout["left"].split_column(
            Layout(name="stats", ratio=1),
            Layout(name="perf", ratio=1),
        )
        return layout

    def generate_stats_table(self) -> Table:
        table = Table(title="Telemetry Stats")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="magenta")
        table.add_row("Runs Started", str(self.stats["run_started"]))
        table.add_row("Runs Finished", str(self.stats["run_finished"]))
        table.add_row("Steps Started", str(self.stats["step_started"]))
        table.add_row("Clicks Performed", str(self.stats["click_performed"]))
        table.add_row("Errors/Failures", str(self.stats["errors"]))
        return table

    def generate_perf_table(self) -> Table:
        table = Table(title="Performance (Avg)")
        table.add_column("Step", style="cyan")
        table.add_column("Duration (s)", style="magenta")
        
        if not self.stats["perf_metrics"]:
            table.add_row("No metrics", "0.00")
            return table

        step_durations = {}
        for m in self.stats["perf_metrics"]:
            data = m.get("data", {})
            step = data.get("step")
            duration = data.get("duration")
            if step and duration is not None:
                if step not in step_durations:
                    step_durations[step] = []
                step_durations[step].append(duration)
        
        for step, durations in sorted(step_durations.items()):
            avg = sum(durations) / len(durations)
            table.add_row(step, f"{avg:.4f}")
        
        return table

    def generate_logs_panel(self) -> Panel:
        if not self.error_logs:
            return Panel("No errors detected.", title="Error Logs")
        log_text = Text("\n".join(self.error_logs), style="red")
        return Panel(log_text, title="Recent Errors/Warnings")

    def run(self):
        layout = self.make_layout()
        with Live(layout, refresh_per_second=4, screen=True):
            while True:
                self.update()
                
                # Update header
                layout["header"].update(Panel(Text("Real-time Telemetry Dashboard", justify="center", style="bold blue")))
                
                # Update body
                layout["stats"].update(self.generate_stats_table())
                layout["perf"].update(self.generate_perf_table())
                layout["logs"].update(self.generate_logs_panel())
                
                # Update footer
                layout["footer"].update(Panel(Text(f"Last updated: {time.strftime('%H:%M:%S')}", justify="right")))
                
                time.sleep(0.5)

if __name__ == "__main__":
    import sys
    telemetry_path = Path("data/telemetry.jsonl")
    if len(sys.argv) > 1:
        telemetry_path = Path(sys.argv[1])
    
    dashboard = TelemetryDashboard(telemetry_path)
    try:
        dashboard.run()
    except KeyboardInterrupt:
        pass
