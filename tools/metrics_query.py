import argparse
import sys
from pathlib import Path
from src.observability.collector import MetricsCollector

def main():
    parser = argparse.ArgumentParser(description="Query system metrics.")
    parser.add_argument("--metric", type=str, help="Name of the metric to query")
    parser.add_argument("--limit", type=int, default=10, help="Number of recent entries to show")
    parser.add_argument("--db", type=str, default="data/metrics.db", help="Path to metrics database")
    parser.add_argument("--collect", action="store_true", help="Run collection from logs before querying")
    parser.add_argument("--logs-dir", type=str, help="Directory containing logs for collection")

    args = parser.parse_args()

    db_path = Path(args.db)
    collector = MetricsCollector(db_path=db_path)

    if args.collect and args.logs_dir:
        print(f"Collecting metrics from {args.logs_dir}...")
        collector.collect_from_logs(Path(args.logs_dir))
        print("Collection complete.")
    elif args.collect and not args.logs_dir:
        print("Error: --logs-dir is required when using --collect")
        sys.exit(1)

    if args.metric:
        print(f"--- Recent entries for '{args.metric}' ---")
        results = collector.get_latest_metrics(metric_name=args.metric, limit=args.limit)
        if not results:
            print("No metrics found.")
        else:
            for r in results:
                print(f"{r['timestamp']:.2f} | {r['value']:.4f} | {r['module']} | {r['run_id']}")
    else:
        print("--- Recent all metrics ---")
        results = collector.get_latest_metrics(limit=args.limit)
        if not results:
            print("No metrics found.")
        else:
            for r in results:
                print(f"{r['timestamp']:.2f} | {r['metric_name']}={r['value']:.4f} | {r['module']} | {r['run_id']}")

if __name__ == "__main__":
    main()
