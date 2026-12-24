import logging
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.config import load_config, resolve_path
from src.monitor_health import HealthMonitor
from src.auditor import Auditor
from src.anomaly_orchestrator import ActionOrchestrator
from src.anomaly_detector import AnomalyDetector
from src.telemetry import TelemetryClient
from src.automated_anomaly_responder import AutomatedAnomalyResponder
from src.recovery import RecoveryEngine
from src.notifications import NotificationManager
from src.analysis_utils import AnalysisUtils
from src.cleanup import run_cleanup

logger = logging.getLogger("SelfHealingEngine")

class SelfHealingEngine:
    """
    The core engine for autonomous system stability and health self-correction.
    Integrates monitoring, auditing, and automated response.
    """
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger("SelfHealingEngine")
        self.consecutive_healthy_cycles = 0
        
        # 1. Initialize Core Monitoring & Auditing
        self.health_monitor = HealthMonitor(config)
        self.auditor = Auditor(config)
        self.orchestrator = ActionOrchestrator(config)
        
        # 2. Initialize Telemetry & Notifications
        self.telemetry_client = self._setup_telemetry()
        self.notification_manager = self._setup_notifications()
        
        # 3. Initialize Recovery & Anomaly Detection
        self.recovery_engine = self._setup_recovery()
        self.anomaly_detector = AnomalyDetector(
            alerting_manager=self.telemetry_client.alerting_manager if self.telemetry_client and self.telemetry_client.alerting_manager else None,
            recovery_engine=self.recovery_engine
        )
        
        # 4. Initialize Responder for Trend-based anomalies
        self.responder = AutomatedAnomalyResponder(
            config=config,
            recovery_engine=self.recovery_engine,
            notification_manager=self.notification_manager,
            run_id="self_healing_loop"
        )

    def _setup_telemetry(self) -> Optional[TelemetryClient]:
        telemetry_cfg = self.config.get("telemetry", {})
        if not telemetry_cfg.get("enabled", True):
            return None
        
        from src.telemetry import AlertingManager, LogNotificationDriver, WebhookNotificationDriver, CSVNotificationDriver
        
        telemetry_file = resolve_path(telemetry_cfg.get("file", "data/telemetry.jsonl"))
        alerting_manager = None
        alerting_cfg = telemetry_cfg.get("alerting", {})
        if alerting_cfg.get("enabled", True):
            drivers = []
            for d_cfg in alerting_cfg.get("drivers", []):
                d_type = d_cfg.get("type")
                if d_type == "log":
                    drivers.append(LogNotificationDriver())
                elif d_type == "webhook":
                    drivers.append(WebhookNotificationDriver(d_cfg["url"]))
                elif d_type == "csv":
                    drivers.append(CSVNotificationDriver(resolve_path(d_cfg["path"])))
            alerting_manager = AlertingManager(drivers)
        return TelemetryClient(telemetry_file, alerting_manager)

    def _setup_notifications(self) -> NotificationManager:
        notification_dir = resolve_path(self.config.get("notifications", {}).get("dir", "data/notifications"))
        return NotificationManager(notification_dir)

    def _setup_recovery(self) -> RecoveryEngine:
        safety_lock_path = resolve_path("safety_mode.lock")
        return RecoveryEngine(
            telemetry_client=self.telemetry_client,
            safety_lock_path=safety_lock_path
        )

    def run_health_cycle(self) -> List[str]:
        """Performs one full cycle of health check, audit, and remediation."""
        actions_taken = []
        self.logger.info("Starting self-healing cycle...")

        # 1. Check overall health
        health_status = self.health_monitor.check_all()
        
        # Update telemetry sampling rate based on health
        if self.telemetry_client:
            if health_status["status"] == "unhealthy":
                self.logger.warning("System unhealthy. Resetting telemetry to high frequency.")
                self.telemetry_client.sampling_rate = 1
                self.consecutive_healthy_cycles = 0
            else:
                self.consecutive_healthy_cycles += 1
                if self.consecutive_healthy_cycles > 5:
                    # Gradually decrease frequency
                    new_rate = min(20, self.telemetry_client.sampling_rate + 1)
                    if new_rate != self.telemetry_client.sampling_rate:
                        self.logger.info(f"System stable for {self.consecutive_healthy_cycles} cycles. Adjusting telemetry sampling rate to {new_rate}.")
                    self.telemetry_client.sampling_rate = new_rate
                else:
                    self.telemetry_client.sampling_rate = 1

        # 2. If unhealthy, audit and orchestrate
        if health_status["status"] == "unhealthy":
            self.logger.warning("System unhealthy. Initiating audit and remediation.")
            # We use get_system_health directly as it provides the structure Orchestrator expects
            audit_data = self.auditor.get_system_health()
            
            # Generate a report file for the human to read later
            report_path = resolve_path(f"data/reports/self_healing_audit_{int(time.time())}.md")
            self.auditor.run_audit(report_path)
            
            # Orchestrate based on audit data
            orchestrated_actions = self.orchestrator.orchestrate(audit_data)
            actions_taken.extend(orchestrated_actions)
            
            if self.telemetry_client:
                self.telemetry_client.emit("recovery_started", data={"reason": "unhealthy_status", "audit_report": str(report_path)})
        else:
            self.logger.info("System healthy. Skipping audit-based remediation.")

        # 3. Trend-based remediation
        telemetry_file = resolve_path(self.config.get("telemetry", {}).get("file", "data/telemetry.jsonl"))
        if telemetry_file.exists():
            # Aggregate metrics from the telemetry file (if they are stored there)
            # Actually, AnalysisUtils.aggregate_metrics looks for metrics.csv files in runs/
            # Let's see if we can use telemetry data for trends too.
            # For now, let's use the runs/ metrics.
            runs_dir = resolve_path(self.config.get("capture", {}).get("out_dir", "data/runs"))
            metrics = AnalysisUtils.aggregate_metrics(runs_dir)
            
            if metrics:
                trends = AnalysisUtils.analyze_trends(metrics)
                if trends:
                    self.logger.info(f"Trends detected: {trends}")
                    responder_actions = self.responder.evaluate_trends(trends, {"run_id": "self_healing_loop"})
                    actions_taken.extend(responder_actions)

        # 4. Automated cleanup (rotation)
        try:
            run_cleanup(self.config)
        except Exception as e:
            self.logger.error(f"Automated cleanup failed: {e}")

        if actions_taken and self.telemetry_client:
            self.telemetry_client.emit("recovery_action_taken", data={"actions": actions_taken})

        return actions_taken

    def observe_event(self, event: Dict[str, Any]):
        """Allow external components to report events to the anomaly detector."""
        self.anomaly_detector.observe_event(event)

    def observe_scan(self, scan_result: Dict[str, Any]):
        """Allow external components to report scan results to the anomaly detector."""
        self.anomaly_detector.observe_scan(scan_result)

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Self-Healing Engine CLI")
    parser.add_argument("--config", default=None, help="Path to config.json")
    parser.add_argument("--interval", type=int, default=300, help="Interval between cycles in seconds")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    )
    
    config = load_config(args.config)
    engine = SelfHealingEngine(config)
    
    print(f"Self-Healing Engine started. Interval: {args.interval}s. Press Ctrl+C to stop.")
    try:
        while True:
            actions = engine.run_health_cycle()
            if actions:
                print(f"[{time.strftime('%H:%M:%S')}] Actions taken: {actions}")
            else:
                print(f"[{time.strftime('%H:%M:%S')}] No actions needed.")
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nSelf-Healing Engine stopped.")

if __name__ == "__main__":
    main()
