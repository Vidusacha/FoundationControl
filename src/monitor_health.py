import logging
import time
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime, timedelta

from src.config import load_config
from src.sheets import SheetsPublisher
from src.monitor import Monitor

class HealthMonitor:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.sheets = SheetsPublisher(config)
        self.logger = logging.getLogger("HealthMonitor")
        self.monitor = Monitor()

    def check_google_connectivity(self) -> Dict[str, bool]:
        """Checks if Google Sheets and Drive APIs are accessible."""
        results = {"sheets": False, "drive": False}
        try:
            # Try to build sheets service
            self.sheets.service()
            results["sheets"] = True
            self.logger.info("Google Sheets connectivity: OK")
        except Exception as e:
            self.logger.error(f"Google Sheets connectivity check failed: {e}")
        
        try:
            # Try to build drive service
            self.sheets.drive_service()
            results["drive"] = True
            self.logger.info("Google Drive connectivity: OK")
        except Exception as e:
            self.logger.error(f"Google Drive connectivity check failed: {e}")
            
        return results

    def audit_logs(self) -> Dict[str, Any]:
        """Scans logs for error and warning patterns."""
        self.logger.info("Auditing logs for error patterns...")
        findings = {}
        log_dir = Path(self.config.get("logging", {}).get("log_dir", "data/logs"))
        
        if not log_dir.exists():
            self.logger.warning(f"Log directory {log_dir} does not exist. Skipping audit.")
            return findings

        # Scan all .log files in the log directory
        for log_file in log_dir.glob("*.log"):
            try:
                file_findings = self.monitor.detect_error_patterns(log_file)
                if file_findings:
                    findings[log_file.name] = file_findings
            except Exception as e:
                self.logger.error(f"Failed to audit log file {log_file}: {e}")
        
        return findings

    def check_data_influx(self) -> Dict[str, Any]:
        """Checks if there has been recent activity in runs or excel files."""
        self.logger.info("Checking data influx...")
        results = {
            "recent_runs": False,
            "excel_updated": False,
            "last_activity": None
        }
        
        now = datetime.now()
        one_day_ago = now - timedelta(days=1)
        
        # Check runs directory
        runs_dir = Path("data/runs")
        if runs_dir.exists():
            latest_run = None
            for run_dir in runs_dir.iterdir():
                if run_dir.is_dir():
                    mtime = datetime.fromtimestamp(run_dir.stat().st_mtime)
                    if mtime > one_day_ago:
                        results["recent_runs"] = True
                        if latest_run is None or mtime > latest_run[1]:
                            latest_run = (run_dir.name, mtime)
            
            if latest_run:
                results["last_activity"] = latest_run[1].isoformat()

        # Check excel file
        excel_file = Path("data/progress.xlsx")
        if excel_file.exists():
            mtime = datetime.fromtimestamp(excel_file.stat().st_mtime)
            if mtime > one_day_ago:
                results["excel_updated"] = True
                if not results["last_activity"] or mtime > datetime.fromisoformat(results["last_activity"]):
                    results["last_activity"] = mtime.isoformat()

        return results

    def check_all(self) -> Dict[str, Any]:
        """Performs a full suite of health checks."""
        self.logger.info("Starting full health check...")
        results = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "connectivity": self.check_google_connectivity(),
            "log_audit": self.audit_logs(),
            "data_influx": self.check_data_influx(),
            "status": "healthy"
        }
        
        # If connectivity is down or significant log errors found, mark unhealthy
        if not all(results["connectivity"].values()):
            results["status"] = "unhealthy"
        
        # If log audit found many errors, mark unhealthy (e.g., more than 5 errors across all logs)
        total_errors = 0
        for file_findings in results["log_audit"].values():
            total_errors += sum(file_findings.values())
        
        if total_errors > 5:
            results["status"] = "unhealthy"
            self.logger.warning(f"High error count detected in logs: {total_errors}")

        return results

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    )
    try:
        config = load_config()
        monitor = HealthMonitor(config)
        status = monitor.check_all()
        print(f"Health Status: {status}")
    except Exception as e:
        print(f"Failed to run health check: {e}")
