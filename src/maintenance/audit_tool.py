import logging
import subprocess
import sys
from pathlib import Path
from typing import Dict, Any

from src.monitor_health import HealthMonitor
from src.config import load_config

logger = logging.getLogger(__name__)

def run_dependency_check() -> bool:
    """Runs deploy.py to check and install dependencies."""
    logger.info("Running dependency check via deploy.py...")
    try:
        # We use sys.executable to ensure we use the same python environment
        # We use shell=True on Windows sometimes but let's try without first
        result = subprocess.run([sys.executable, "deploy.py"], capture_output=True, text=True)
        if result.returncode == 0:
            logger.info("Dependency check passed.")
            return True
        else:
            logger.error(f"Dependency check failed: {result.stderr}")
            return False
    except Exception as e:
        logger.error(f"Error running dependency check: {e}")
        return False

def run_health_audit() -> Dict[str, Any]:
    """Performs system health audit."""
    logger.info("Running system health audit...")
    try:
        config = load_config()
        monitor = HealthMonitor(config)
        audit_results = monitor.check_all()
        
        # We want to return a summary that is easy to read in the report
        summary = {
            "status": audit_results["status"],
            "timestamp": audit_results["timestamp"],
            "connectivity": audit_results["connectivity"],
            "log_audit": audit_results["log_audit"],
            "data_influx": audit_results["data_influx"]
        }
        return summary
    except Exception as e:
        logger.error(f"Health audit failed: {e}")
        return {"status": "error", "error": str(e)}

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    print("--- Dependency Check ---")
    dep_ok = run_dependency_check()
    print(f"Dependency Check: {'OK' if dep_ok else 'FAILED'}")
    
    print("\n--- Health Audit ---")
    audit_result = run_health_audit()
    print(f"Health Audit Result: {audit_result}")
