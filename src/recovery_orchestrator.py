import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime

import pandas as pd

from src.monitor import Monitor, RunStatus
from src.monitor_health import HealthMonitor
from src.recovery import RecoveryEngine, AnomalyType, RecoveryAction, AnomalyContext
from src.exceptions import RecoverableError, FatalError

logger = logging.getLogger("RecoveryOrchestrator")

class RecoveryOrchestrator:
    def __init__(
        self,
        monitor: Monitor,
        engine: RecoveryEngine,
        health_monitor: HealthMonitor,
        log_path: Path = Path("data/logs/recovery_actions.log"),
        progress_path: Path = Path("data/progress.xlsx")
    ):
        self.monitor = monitor
        self.engine = engine
        self.health_monitor = health_monitor
        self.log_path = Path(log_path)
        self.progress_path = Path(progress_path)
        
        # Mapping of error type strings to exception classes
        self.error_type_to_exception: Dict[str, type] = {}
        
        # Ensure directories exist
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize progress file if not exists
        if not self.progress_path.exists():
            df = pd.DataFrame(columns=["timestamp", "run_id", "error_type", "action", "status", "details"])
            df.to_excel(self.progress_path, index=False)

    def register_error_type(self, error_type_str: str, exception_class: type):
        """Maps an error type string to an exception class."""
        self.error_type_to_exception[error_type_str] = exception_class

    def _log_action(self, run_id: str, error_type: str, action: str, status: str, details: str):
        # Log to text file
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(f"[{timestamp}] Run: {run_id} | Error: {error_type} | Action: {action} | Status: {status} | Details: {details}\n")
        except Exception as e:
            logger.error(f"Failed to write to log file: {e}")

        # Log to Excel
        try:
            df = pd.read_excel(self.progress_path)
            new_row = {
                "timestamp": timestamp,
                "run_id": run_id,
                "error_type": error_type,
                "action": action,
                "status": status,
                "details": details
            }
            df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
            df.to_excel(self.progress_path, index=False)
        except Exception as e:
            logger.error(f"Failed to update progress Excel: {e}")

    def handle_run_error(self, run_id: str) -> bool:
        """Analyzes a run and attempts recovery if an error is found."""
        status = self.monitor.analyze_run(run_id)
        
        if status == RunStatus.SUCCESS:
            return True
        
        # Normalize error type string
        # RunStatus values are like "Sheets failed", "OCR failed", etc.
        # We'll convert them to snake_case or similar for easier mapping
        error_type_str = str(status).lower().replace(" ", "_")
        
        # If it's "other_error", try to get more specific info
        if status == RunStatus.OTHER_ERROR:
            log_path = self.monitor.logs_dir / f"run_{run_id}.log"
            findings = self.monitor.detect_error_patterns(log_path)
            if findings:
                # Pick the first finding (e.g., "connection_error")
                error_type_str = list(findings.keys())[0]
                logger.info(f"More specific error found: {error_type_str}")

        logger.info(f"Error detected in run {run_id}: {error_type_str}")

        # Trigger recovery
        try:
            trigger = None
            # 1. Check if it's an AnomalyType (e.g., "PROCESS_UNRESPONSIVE")
            # AnomalyType members are uppercase, so we check case-insensitively
            for name, member in AnomalyType.__members__.items():
                if name.lower() == error_type_str:
                    trigger = member
                    break
            
            # 2. Check if it's a registered error type string
            if trigger is None and error_type_str in self.error_type_to_exception:
                trigger = self.error_type_to_exception[error_type_str]()
            
            # 3. Check if it's a registered exception
            if trigger is None:
                normalized_error = error_type_str.replace("_", "")
                for exc_name, exc_class in self.engine.exception_registry.items():
                    if exc_name.lower().replace("_", "") == normalized_error:
                        trigger = exc_class()
                        break
            
            if trigger is None:
                logger.warning(f"Could not map error {error_type_str} to known type. Using fallback.")
                trigger = RecoverableError(f"Unmapped error: {error_type_str}")

            # Perform recovery
            logger.info(f"Attempting recovery for {error_type_str} in run {run_id}")
            success = self.engine.attempt_recovery(trigger, context={"run_id": run_id})
            action_name = self.engine.last_action_name
            
            if success:
                # Verification
                logger.info(f"Recovery attempt successful for {run_id}. Verifying...")
                # Use HealthMonitor for verification
                health_status = self.health_monitor.check_all()
                if health_status["status"] == "healthy":
                    logger.info(f"Verification successful for {run_id}.")
                    self._log_action(run_id, error_type_str, action_name or "unknown", "success", "Health check passed")
                    return True
                else:
                    logger.warning(f"Verification failed for {run_id}. Health status: {health_status['status']}")
                    self._log_action(run_id, error_type_str, action_name or "unknown", "failed_verification", f"Health check: {health_status['status']}")
                    return False
            else:
                logger.error(f"Recovery attempt failed for {run_id}")
                self._log_action(run_id, error_type_str, action_name or "unknown", "failed", "Engine reported failure")
                return False

        except Exception as e:
            logger.error(f"Critical error in handle_run_error: {e}")
            self._log_action(run_id, error_type_str, "none", "error", str(e))
            return False

    def run_periodic_check(self, run_ids: List[str]):
        """Periodically check all runs."""
        for run_id in run_ids:
            self.handle_run_error(run_id)
