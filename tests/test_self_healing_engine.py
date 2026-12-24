import pytest
from unittest.mock import MagicMock, patch
from pathlib import Path
from src.self_healing_engine import SelfHealingEngine

@pytest.fixture
def mock_config():
    return {
        "telemetry": {"enabled": True, "file": "data/telemetry.jsonl"},
        "notifications": {"dir": "data/notifications"},
        "capture": {"out_dir": "data/runs"},
        "remediation": {
            "error_threshold": 3,
            "max_log_size_mb": 500,
            "min_free_gb": 5,
            "cooldown_seconds": 300
        }
    }

@pytest.fixture
def engine(mock_config):
    with patch("src.self_healing_engine.HealthMonitor"), \
         patch("src.self_healing_engine.Auditor"), \
         patch("src.self_healing_engine.ActionOrchestrator"), \
         patch("src.self_healing_engine.TelemetryClient") as mock_telemetry, \
         patch("src.self_healing_engine.NotificationManager"), \
         patch("src.self_healing_engine.RecoveryEngine"), \
         patch("src.self_healing_engine.AnomalyDetector"), \
         patch("src.self_healing_engine.AutomatedAnomalyResponder"), \
         patch("src.self_healing_engine.AnalysisUtils"):
        
        # Initialize the mock to have a sampling_rate attribute
        mock_telemetry.return_value.sampling_rate = 1
        
        return SelfHealingEngine(mock_config)

def test_run_health_cycle_healthy(engine):
    engine.health_monitor.check_all.return_value = {"status": "healthy"}
    
    actions = engine.run_health_cycle()
    
    assert actions == []
    engine.health_monitor.check_all.assert_called_once()

def test_run_health_cycle_unhealthy(engine):
    engine.health_monitor.check_all.return_value = {"status": "unhealthy"}
    engine.auditor.get_system_health.return_value = {"status": "unhealthy", "issues": []}
    engine.auditor.run_audit.return_value = None
    engine.orchestrator.orchestrate.return_value = ["action1", "action2"]
    
    # Mock AnalysisUtils to return nothing for trends
    engine.anomaly_detector.observe_event = MagicMock()
    
    actions = engine.run_health_cycle()
    
    assert "action1" in actions
    assert "action2" in actions
    engine.auditor.run_audit.assert_called_once()
    engine.orchestrator.orchestrate.assert_called_once()

def test_observe_event(engine):
    engine.anomaly_detector.observe_event = MagicMock()
    engine.observe_event({"test": "event"})
    engine.anomaly_detector.observe_event.assert_called_once_with({"test": "event"})

def test_observe_scan(engine):
    engine.anomaly_detector.observe_scan = MagicMock()
    engine.observe_scan({"test": "scan"})
    engine.anomaly_detector.observe_scan.assert_called_once_with({"test": "scan"})

def test_telemetry_adaptive_sampling(engine):
    # 1. Unhealthy case
    engine.health_monitor.check_all.return_value = {"status": "unhealthy"}
    engine.run_health_cycle()
    assert engine.telemetry_client.sampling_rate == 1
    assert engine.consecutive_healthy_cycles == 0

    # 2. Healthy case - first few cycles
    engine.health_monitor.check_all.return_value = {"status": "healthy"}
    for _ in range(5):
        engine.run_health_cycle()
    assert engine.telemetry_client.sampling_rate == 1
    assert engine.consecutive_healthy_cycles == 5

    # 3. Healthy case - increase sampling rate
    engine.run_health_cycle()
    assert engine.telemetry_client.sampling_rate == 2
    assert engine.consecutive_healthy_cycles == 6

    # 4. Gradual increase
    for _ in range(20): # enough to reach max 20
        engine.run_health_cycle()
    assert engine.telemetry_client.sampling_rate == 20

