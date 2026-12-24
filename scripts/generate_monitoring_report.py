import argparse
import json
from pathlib import Path
from src.analysis_utils import AnalysisUtils

def main():
    parser = argparse.ArgumentParser(description="Generate performance monitoring report.")
    parser.add_argument("--runs-dir", required=True, help="Directory containing runs (e.g., data/runs)")
    parser.add_argument("--output", required=True, help="Output report path")
    args = parser.parse_args()

    runs_dir = Path(args.runs_dir)
    output_path = Path(args.output)

    print(f"Aggregating metrics from {runs_dir}...")
    metrics = AnalysisUtils.aggregate_metrics(runs_dir)
    print(f"Collected {len(metrics)} metric samples.")

    if not metrics:
        print("No metrics found. Report will be empty.")
        analysis = {}
    else:
        print("Analyzing trends...")
        analysis = AnalysisUtils.analyze_trends(metrics)

    report = {
        "report_generated_at": str(Path().absolute()), # placeholder
        "analysis": analysis,
        "raw_sample_count": len(metrics)
    }

    # For a markdown report as requested in the task
    md_report = f"# Performance Monitoring Report\n\n"
    if not analysis:
        md_report += "No data collected.\n"
    else:
        md_report += f"## Summary\n"
        md_report += f"- Total Samples: {analysis['count']}\n"
        md_report += f"- Avg CPU: {analysis['cpu']['avg']:.2f}%\n"
        md_report += f"- Max CPU: {analysis['cpu']['max']:.2f}%\n"
        md_report += f"- CPU Trend: {analysis['cpu']['trend']}\n\n"
        
        md_report += f"## Memory\n"
        md_report += f"- Avg RSS: {analysis['memory_rss']['avg']:.2f} MB\n"
        md_report += f"- Max RSS: {analysis['memory_rss']['max']:.2f} MB\n"
        md_report += f"- RSS Trend: {analysis['memory_rss']['trend']}\n\n"
        
        md_report += f"## Disk IO\n"
        md_report += f"- Avg Read Count: {analysis['disk_io']['avg_read']:.2f}\n"
        md_report += f"- Avg Write Count: {analysis['disk_io']['avg_write']:.2f}\n"

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(md_report, encoding="utf-8")
    print(f"Report written to {output_path}")

if __name__ == "__main__":
    main()
