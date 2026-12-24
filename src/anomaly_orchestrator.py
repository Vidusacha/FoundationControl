import logging
import time
from typing import Any, Dict, List, Optional
from .cleanup import run_cleanup
from .scheduler_manager import SchedulerManager
from .resource_manager import ResourceManager

logger = logging.getLogger("AnomalyOrchestrator")

class ActionOrchestrator:
    """
    Maps detected anomalies from audit reports to corrective actions.
    """
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.remediation_cfg = config.get("remediation", {})
        self.scheduler = SchedulerManager(config)
        self.resource_manager = ResourceManager(self, config)
        self._components: Dict[str, Any] = {}
        self.cooldown_cfg = self.remediation_cfg.get("cooldown_seconds", 300)
        self._last_action_times: Dict[str, float] = {}

    def _is_in_cooldown(self, action_type: str) -> bool:
        last_time = self._last_action_times.get(action_type, 0)
        return (time.time() - last_time) < self.cooldown_cfg

    def register_component(self, name: str, component: Any):
        self._components[name] = component

    def apply_throttle(self, name: str, factor: float):
        if name in self._components:
            if self._is_in_cooldown(f"throttle_{name}"):
                logger.info(f"Throttle skipped due to cooldown for {name}.")
                return

            if hasattr(self._components[name], "set_throttle"):
                self._components[name].set_throttle(factor)
                self._last_action_times[f"throttle_{name}"] = time.time()
                logger.info(f"Applied throttle to {name} with factor {factor}")
            else:
                logger.warning(f"Component {name} does not support throttling.")
        else:
            logger.warning(f"Attempted to throttle unknown component: {name}")

    def trigger_cleanup(self, target_type: str = 'all') -> int:
        if self._is_in_cooldown('cleanup'):
            logger.info("Cleanup skipped due to cooldown.")
            return 0
        deleted = run_cleanup(self.config, target_type=target_type)
        self._last_action_times['cleanup'] = time.time()
        logger.info(f"Cleanup triggered: deleted {deleted} items.")
        return deleted

    def orchestrate(self, audit_data: Dict[str, Any]) -> List[str]:
        """
        Analyzes audit data and executes corrective actions if thresholds are exceeded.
        Returns a list of actions taken.
        """
        actions_taken = []
        cleanup_triggered = False

        # 1. Monitor Anomalies: High failure rate in runs
        monitor_data = audit_data.get("monitor", {})
        runs = monitor_data.get("runs", {})
        for status, count in runs.items():
            threshold = self.remediation_cfg.get("error_threshold", 3)
            if status.lower() in ("failed", "error analyzing", "error") and count >= threshold:
                logger.warning(f"Anomaly detected: {count} runs with status '{status}'. Threshold: {threshold}. Triggering cleanup.")
                deleted = self.trigger_cleanup()
                if deleted > 0:
                    actions_taken.append(f"Corrective action: run_cleanup() executed (deleted {deleted} items) due to {count} '{status}' runs.")
                    cleanup_triggered = True
                else:
                    logger.info("Cleanup skipped due to cooldown or no items to clean.")
                break # Only one cleanup needed

        # 2. Cleanup Anomalies: Large log directory
        if not cleanup_triggered:
            cleanup_data = audit_data.get("cleanup", {})
            log_size_mb = cleanup_data.get("log_dir_size_mb", 0)
            log_size_threshold = self.remediation_cfg.get("max_log_size_mb", 500)
            if log_size_mb > log_size_threshold:
                logger.warning(f"Anomaly detected: Log directory size {log_size_mb} MB exceeds {log_size_threshold} MB. Triggering cleanup.")
                deleted = self.trigger_cleanup(target_type='logs')
                actions_taken.append(f"Corrective action: run_cleanup() executed (deleted {deleted} items) due to large log size ({log_size_mb} MB).")
                cleanup_triggered = True

        # 3. Scheduler Anomalies: Too many active tasks
        scheduler_data = audit_data.get("scheduler", {})
        active_tasks_count = scheduler_data.get("active_tasks_count", 0)
        task_threshold = self.remediation_cfg.get("max_active_tasks", 10)
        if active_tasks_count > task_threshold:
            logger.warning(f"Anomaly detected: {active_tasks_count} active tasks exceeds threshold {task_threshold}.")
            actions_taken.append(f"Notice: High number of active tasks ({active_tasks_count}) detected. Automatic termination not implemented.")

        # 4. Disk Anomalies: Low free space
        if not cleanup_triggered:
            disk_data = audit_data.get("disk_usage", {})
            free_gb = disk_data.get("root_free_gb", 100)
            disk_threshold = self.remediation_cfg.get("min_free_gb", 5)
            if free_gb < disk_threshold:
                logger.warning(f"Anomaly detected: Low disk space ({free_gb} GB). Threshold: {disk_threshold} GB. Triggering cleanup.")
                deleted = self.trigger_cleanup(target_type='all')
                actions_taken.append(f"Corrective action: run_cleanup() executed (deleted {deleted} items) due to low disk space ({free_gb} GB).")
                cleanup_triggered = True

        # 5. Predictive Anomalies: Proactive remediation
        predictive_anomalies = audit_data.get("predictive_anomalies", [])
        if predictive_anomalies:
            resource_actions = self.resource_manager.handle_predictive_anomalies(predictive_anomalies)
            actions_taken.extend(resource_actions)

        return actions_taken
