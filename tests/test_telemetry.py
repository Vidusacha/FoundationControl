import json
import time
from pathlib import Path
import pytest
from unittest.mock import MagicMock, patch
from src.telemetry import (
    TelemetryEvent, 
    LogNotificationDriver, 
    WebhookNotificationDriver, 
    CSVNotificationDriver,
    AlertingManager, 
    TelemetryClient
)

def test_telemetry_event_json():
    event = TelemetryEvent(event_type="test", data={"key": "value"})
    event_json = event.to_json()
    event_dict = json.loads(event_json)
    assert event_dict["event_type"] == "test"
    assert event_dict["data"]["key"] == "value"

def test_log_notification_driver():
    logger = MagicMock()
    driver = LogNotificationDriver(logger=logger)
    driver.notify("test message")
    logger.warning.assert_called_once_with("ALERT: test message")

@patch("requests.post")
def test_webhook_notification_driver(mock_post):
    mock_post.return_value.status_code = 200
    driver = WebhookNotificationDriver("http://test.com/webhook")
    driver.notify("test message")
    mock_post.assert_called_once()
    assert mock_post.call_args[1]["json"] == {"content": "test message"}

def test_csv_notification_driver(tmp_path):
    csv_file = tmp_path / "alerts.csv"
    driver = CSVNotificationDriver(csv_file)
    driver.notify("test csv message")
    
    assert csv_file.exists()
    with open(csv_file, "r", encoding="utf-8") as f:
        lines = f.readlines()
        assert len(lines) == 2  # Header + 1 row
        assert "test csv message" in lines[1]

def test_alerting_manager_threshold(tmp_path):
    telemetry_file = tmp_path / "telemetry.jsonl"
    driver = MagicMock()
    manager = AlertingManager(drivers=[driver])
    client = TelemetryClient(telemetry_file=telemetry_file, alerting_manager=manager)
    
    # Add 2 errors
    client.emit("error")
    client.emit("error")
    
    driver.notify.assert_not_called()
    
    # Add 3rd error
    client.emit("error")
    driver.notify.assert_called_once()

def test_telemetry_client_emit(tmp_path):
    telemetry_file = tmp_path / "telemetry.jsonl"
    client = TelemetryClient(telemetry_file=telemetry_file)
    
    client.emit("test_event", run_id="run_1", data={"foo": "bar"})
    
    assert telemetry_file.exists()
    with open(telemetry_file, "r") as f:
        lines = f.readlines()
        assert len(lines) == 1
        event = json.loads(lines[0])
        assert event["event_type"] == "test_event"
        assert event["run_id"] == "run_1"
        assert event["data"]["foo"] == "bar"

def test_telemetry_client_alerting(tmp_path):
    telemetry_file = tmp_path / "telemetry.jsonl"
    driver = MagicMock()
    manager = AlertingManager(drivers=[driver])
    client = TelemetryClient(telemetry_file=telemetry_file, alerting_manager=manager)
    
    # Add 3 errors to trigger threshold
    for _ in range(3):
        client.emit("error")
        
    assert driver.notify.called
