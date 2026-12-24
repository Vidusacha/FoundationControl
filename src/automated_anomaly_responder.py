import logging
from enum import Enum
from typing import Any, Dict, List, Optional
from pathlib import Path

from .recovery import RecoveryEngine
from .notifications import NotificationManager

logger = logging.getLogger("AutomatedAnomalyResponder")

class ActionProfile(Enum):
    RESTART_PROCESS = "restart_process"
    CLEAR_CACHE = "clear_cache"
    NOTIFY_USER = "notify_user"
    ADJUST_SETTINGS = "adjust_settings"

class AutomatedAnomalyResponder:
    """
    Decision engine that takes AnalysisUtils data as input and selects an appropriate ActionProfile.
    """
    def __init__(
        self,
        config: Dict[str, Any],
        recovery_engine: RecoveryEngine,
        notification_manager: NotificationManager,
        manifest: Optional[Dict[str, Any]] = None,
        run_id: Optional[str] = None
    ):
        self.config = config
        self.remediation_cfg = config.get("anomaly_response", {})
        self.recovery_engine = recovery_engine
        self.notification_manager = notification_manager
        self.manifest = manifest
        self.run_id = run_id
        self.dry_run = self.remediation_cfg.get("dry_run", True)
        self.enabled = self.remediation_cfg.get("enabled", False)

    def _log_to_manifest(self, message: str, level: str = "info") -> None:
        if self.manifest is not None:
            if "log" not in self.manifest:
                self.manifest["log"] = []
            log_entry = {
                "timestamp": None, # Will be added if needed
                "level": level,
                "message": message,
                "automated": True
            }
            self.manifest["log"].append(log_entry)

    def _execute_action(self, action_name: str, context: Dict[str, Any]) -> bool:
        if self.dry_run:
            msg = f"[DRY RUN] Would execute action: {action_name} with context {context}"
            logger.info(msg)
            self._log_to_manifest(msg)
            return True

        # Safety check: respect the safety lock
        if self.recovery_engine.safety_lock_path and self.recovery_engine.safety_lock_path.exists():
            msg = f"Automated action {action_name} BLOCKED due to safety lock at {self.recovery_engine.safety_lock_path}"
            logger.warning(msg)
            self._log_to_manifest(msg, level="warning")
            return False

        logger.info(f"Executing automated action: {action_name}")
        
        # Map internal action name to recovery engine action name
        # For simplicity, we assume they are mostly the same or mapped
        # In a real system, we'd have a proper mapping.
        
        # We'll try to use the recovery engine to execute it.
        # We need to find a way to tell RecoveryEngine to execute a specific action by name.
        # RecoveryEngine doesn't have an 'execute_by_name' method.
        # Let's add one or use a workaround.
        
        # Workaround: Use recovery_engine.attempt_recovery with a custom AnomalyContext
        # but that might be too complex.
        
        # Let's assume the recovery_engine is already configured with these actions.
        # We will use a custom AnomalyType for automated responses if needed, 
        # but the task says we select an ActionProfile.
        
        # Actually, let's just implement the actions here or call them via the recovery engine's registry.
        
        # For now, let's use the registry to find the function and call it.
        
        func = self.recovery_engine.action_registry.get(action_name)
        if func:
            success = func(**context)
            if success:
                self._log_to_manifest(f"Successfully executed action: {action_name}")
                return True
            else:
                self._log_to_manifest(f"Failed to execute action: {action_name}", level="error")
                return False
        else:
            logger.error(f"Action {action_name} not found in recovery registry")
            self._log_to_manifest(f"Failed to execute action: {action_name} (not found)", level="error")
            return False

    def evaluate_trends(self, trends: Dict[str, Any], context: Dict[str, Any]) -> List[str]:
        """
        Evaluates trends and returns a list of actions taken.
        """
        if not self.enabled:
            return []

        actions_taken = []
        rules = self.remediation_cfg.get("rules", [])

        for rule in rules:
            metric = rule.get("metric")
            if metric not in trends:
                continue

            metric_data = trends[metric]
            match = False

            # Check trend
            target_trend = rule.get("trend")
            if target_trend and metric_data.get("trend") != target_trend:
                continue

            # Check thresholds
            if "max_threshold" in rule and metric_data.get("max", 0) <= rule["max_threshold"]:
                continue
            
            if "avg_threshold" in rule:
                avg_val = metric_data.get("avg", 0)
                target_trend = rule.get("trend")
                if target_trend == "decreasing":
                    # Anomaly if avg < threshold. So skip if avg >= threshold.
                    if avg_val >= rule["avg_threshold"]:
                        continue
                else:
                    # Anomaly if avg > threshold. So skip if avg <= threshold.
                    if avg_val <= rule["avg_threshold"]:
                        continue


            match = True

            if match:
                action_name = rule.get("action")
                if action_name:
                    # Special handling for notify_user
                    if action_name == "notify_user":
                        if not self.dry_run:
                            self.notification_manager.notify_critical(
                                self.run_id or "unknown", 
                                f"Automated Anomaly Detection: {metric} trend is {metric_data.get('trend')}",
                                context
                            )
                        msg = f"Automated action: notify_user due to {metric} {metric_data.get('trend')}"
                        logger.info(msg)
                        actions_taken.append(msg)
                        self._log_to_manifest(msg)
                    else:
                        success = self._execute_action(action_name, context)
                        if success:
                            msg = f"Automated action: {action_name} due to {metric} {metric_data.get('trend')}"
                            actions_taken.append(msg)
                            self._log_to_manifest(msg)
                        else:
                            msg = f"Automated action: {action_name} FAILED due to {metric} {metric_data.get('trend')}"
                            actions_taken.append(msg)
                            self._log_to_manifest(msg, level="error")

        return actions_taken