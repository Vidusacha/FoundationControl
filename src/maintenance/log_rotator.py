import shutil
import logging
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

logger = logging.getLogger(__name__)

def rotate_logs(log_dir: Path, archive_dir: Path, days: int) -> int:
    """Rotates logs: moves old logs to archive and compresses them."""
    if not log_dir.exists():
        return 0

    cutoff = datetime.now() - timedelta(days=days)
    archived_count = 0

    for log_file in log_dir.glob("*.log*"):
        try:
            mtime = datetime.fromtimestamp(log_file.stat().st_mtime)
            if mtime < cutoff:
                archive_path = archive_dir / f"{log_file.name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
                
                with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                    zipf.write(log_file, arcname=log_file.name)
                
                log_file.unlink()
                logger.info(f"Archived log: {log_file.name} -> {archive_path.name}")
                archived_count += 1
        except Exception as e:
            logger.error(f"Failed to rotate log {log_file}: {e}")

    return archived_count

def archive_runs(runs_dir: Path, archive_dir: Path, days: int) -> int:
    """Archives old run directories into zip files."""
    if not runs_dir.exists():
        return 0

    cutoff = datetime.now() - timedelta(days=days)
    archived_count = 0

    for run_dir in runs_dir.iterdir():
        if run_dir.is_dir():
            try:
                mtime = datetime.fromtimestamp(run_dir.stat().st_mtime)
                if mtime < cutoff:
                    archive_path = archive_dir / f"{run_dir.name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
                    
                    # Create a zip file of the directory
                    with zipfile.ZipFile(archive_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                        for file in run_dir.rglob('*'):
                            zipf.write(file, arcname=file.relative_to(run_dir))
                    
                    shutil.rmtree(run_dir)
                    logger.info(f"Archived run: {run_dir.name} -> {archive_path.name}")
                    archived_count += 1
            except Exception as e:
                logger.error(f"Failed to archive run {run_dir}: {e}")

    return archived_count

if __name__ == "__main__":
    import argparse
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--type", choices=["logs", "runs", "all"], default="all")
    args = parser.parse_args()

    LOG_DIR = Path("data/logs")
    RUNS_DIR = Path("data/runs")
    ARCHIVE_LOGS_DIR = Path("data/archive/logs")
    ARCHIVE_RUNS_DIR = Path("data/archive/runs")

    if args.type in ("logs", "all"):
        l_count = rotate_logs(LOG_DIR, ARCHIVE_LOGS_DIR, args.days)
        print(f"Archived {l_count} log files.")

    if args.type in ("runs", "all"):
        r_count = archive_runs(RUNS_DIR, ARCHIVE_RUNS_DIR, args.days)
        print(f"Archived {r_count} run directories.")
