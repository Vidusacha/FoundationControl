import json
import time
import logging
import requests
import csv
import datetime
from dataclasses import dataclass, asdict, field
from pathlib import Path
from typing import List, Dict, Any, Optional, Protocol

@dataclass
class TelemetryEvent:
    event_type: str
    timestamp: float = field(default_factory=time.time)
    run_id: Optional[str] = None
    data: Dict[str, Any] = field(default_factory=dict)

    def to_json(self) -> str:
        return json.dumps(asdict(self))

class NotificationDriver(Protocol):
    def notify(self, message: str):
        ...

class LogNotificationDriver:
    def __init__(self, logger: Optional[logging.Logger] = None):
        self.logger = logger or logging.getLogger("telemetry")
    def notify(self, message: str):
        self.logger.warning(f"ALERT: {message}")

class WebhookNotificationDriver:
    def __init__(self, webhook_url: str):
        self.webhook_url = webhook_url

    def notify(self, message: str):
        payload = {"content": message}
        try:
            response = requests.post(self.webhook_url, json=payload, timeout=5)
            if response.status_code >= 400:
                logging.getLogger("telemetry").error(f"Webhook error: {response.status_code} - {response.text}")
        except Exception as e:
            logging.getLogger("telemetry").error(f"Failed to send webhook: {e}")

class CSVNotificationDriver:
    def __init__(self, file_path: Path):
        self.file_path = file_path
        if not self.file_path.exists():
            with open(self.file_path, "w", encoding="utf-8", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["timestamp", "message"])

    def notify(self, message: str):
        timestamp = datetime.datetime.now().isoformat()
        try:
            with open(self.file_path, "a", encoding="utf-8", newline="") as f:
                writer = csv.writer(f)
                writer.writerow([timestamp, message])
        except Exception as e:
            logging.getLogger("telemetry").error(f"Failed to write to CSV: {e}")

class AlertingManager:
    def __init__(self, drivers: List[NotificationDriver]):
        self.drivers = drivers
        self.history: List[Dict[str, Any]] = []

    def add_event(self, event: Dict[str, Any]):
        self.history.append(event)
        # Clean up old history (e.g., older than 10 mins)
        now = time.time()
        self.history = [e for e in self.history if now - e["timestamp"] < 600]

    def check_thresholds(self):
        """
        Basic threshold check: if more than 3 errors occur in the last 5 minutes.
        """
        now = time.time()
        five_mins_ago = now - 300
        recent_errors = [
            e for e in self.history 
            if e["event_type"] == "error" and e["timestamp"] > five_mins_ago
        ]
        
        if len(recent_errors) >= 3:
            self.trigger_alert(f"High error rate detected: {len(recent_errors)} errors in the last 5 minutes!")

    def trigger_alert(self, message: str):
        for driver in self.drivers:
            driver.notify(message)

    def notify_critical(self, run_id: str, error: str, context: Dict[str, Any]):
        message = f"CRITICAL ERROR in run {run_id}: {error}\nContext: {json.dumps(context)}"
        self.trigger_alert(message)

class TelemetryClient:
    def __init__(
        self, 
        telemetry_file: Path, 
        alerting_manager: Optional[AlertingManager] = None,
        anomaly_detector: Any = None
    ):
        self.telemetry_file = telemetry_file
        self.alerting_manager = alerting_manager
        self.anomaly_detector = anomaly_detector
        self.sampling_rate = 1
        self._event_count = 0

    def emit(self, event_type: str, run_id: Optional[str] = None, data: Dict[str, Any] = None):
        self._event_count += 1
        if self.sampling_rate > 1 and self._event_count % self.sampling_rate != 0:
            return

        event = TelemetryEvent(
            event_type=event_type,
            run_id=run_id,
            data=data or {}
        )
        event_dict = asdict(event)
        
        with open(self.telemetry_file, "a", encoding="utf-8") as f:
            f.write(event.to_json() + "\n")
        
        if self.alerting_manager:
            self.alerting_manager.add_event(event_dict)
            if event_type == "error":
                self.alerting_manager.check_thresholds()
        
        if self.anomaly_detector:
            self.anomaly_detector.observe_event(event_dict)
            if hasattr(self.anomaly_detector, 'check_predictive_anomalies'):
                anomalies = self.anomaly_detector.check_predictive_anomalies()
                if anomalies and self.alerting_manager:
                    for anomaly in anomalies:
                        self.alerting_manager.trigger_alert(f"PREDICTIVE ALERT: {anomaly.description}")

class TelemetryParser:
    def __init__(self, telemetry_file: Path):
        self.telemetry_file = telemetry_file

    def parse_all_events(self) -> List[Dict[str, Any]]:
        events = []
        if not self.telemetry_file.exists():
            return events

        with open(self.telemetry_file, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    event = json.loads(line.strip())
                    events.append(event)
                except json.JSONDecodeError:
                    continue
        return events

