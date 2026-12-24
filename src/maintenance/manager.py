import logging
import argparse
from pathlib import Path
from src.maintenance.log_rotator import rotate_logs, archive_runs
from src.maintenance.audit_tool import run_dependency_check, run_health_audit
from src.config import load_config

logger = logging.getLogger(__name__)

def main():
    parser = argparse.ArgumentParser(description="FoundationControl Maintenance Manager")
    parser.add_argument("--task", choices=["logs", "audit", "all"], required=True, help="Maintenance task to run")
    parser.add_argument("--days", type=int, default=7, help="Retention days for logs/runs")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    )
    
    config = load_config()
    
    # Paths from config if possible, else defaults
    LOG_DIR = Path(config.get("logging", {}).get("dir", "data/logs"))
    RUNS_DIR = Path(config.get("capture", {}).get("out_dir", "data/runs"))
    ARCHIVE_LOGS_DIR = Path("data/archive/logs")
    ARCHIVE_RUNS_DIR = Path("data/archive/runs")

    if args.task in ("logs", "all"):
        print(f"Running log and run rotation (retention: {args.days} days)...")
        l_count = rotate_logs(LOG_DIR, ARCHIVE_LOGS_DIR, args.days)
        print(f"Archived {l_count} log files.")
        
        r_count = archive_runs(RUNS_DIR, ARCHIVE_RUNS_DIR, args.days)
        print(f"Archived {r_count} run directories.")

    if args.task in ("audit", "all"):
        print("\nRunning dependency check...")
        dep_ok = run_dependency_check()
        print(f"Dependency Check: {'OK' if dep_ok else 'FAILED'}")
        
        print("\nRunning health audit...")
        audit_result = run_health_audit()
        print(f"Health Audit Result: {audit_result}")

if __name__ == "__main__":
    main()
