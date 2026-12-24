import json
from pathlib import Path
from collections import defaultdict

def generate_performance_report(telemetry_file: Path):
    if not telemetry_file.exists():
        print(f"Telemetry file not found: {telemetry_file}")
        return

    metrics = defaultdict(list)

    with open(telemetry_file, "r", encoding="utf-8") as f:
        for line in f:
            try:
                event = json.loads(line)
                if event.get("event_type") == "perf_metric":
                    data = event.get("data", {})
                    step = data.get("step")
                    duration = data.get("duration")
                    if step and duration is not None:
                        metrics[step].append(duration)
            except json.JSONDecodeError:
                continue

    if not metrics:
        print("No performance metrics found in telemetry file.")
        return

    print("--- Performance Report ---")
    print(f"{'Step':<20} | {'Avg Duration (s)':<15} | {'Count':<10}")
    print("-" * 50)
    
    for step, durations in sorted(metrics.items()):
        avg_duration = sum(durations) / len(durations)
        print(f"{step:<20} | {avg_duration:<15.4f} | {len(durations):<10}")
    print("-" * 50)

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        path = Path(sys.argv[1])
    else:
        path = Path("data/telemetry.jsonl")
    generate_performance_report(path)
