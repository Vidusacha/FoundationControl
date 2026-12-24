from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .recovery import AnomalyType, AnomalyContext

logger = logging.getLogger("anomaly_detector")

@dataclass
class AnomalyDetector:
    """
    Detects anomalies in system performance and error patterns
    to allow for proactive/pre-emptive recovery.
    """
    alerting_manager: Any = None
    recovery_engine: Any = None
    window_size: int = 100
    # history: List of recent scan results or telemetry events
    history: List[Dict[str, Any]] = field(default_factory=list)
    
    # Thresholds
    error_rate_threshold: float = 0.2  # 20% error rate in window
    confidence_drift_threshold: float = 0.15  # 15% drop in avg confidence
    
    def observe_scan(self, scan_result: Dict[str, Any]) -> None:
        """Observe a single scan result from ScannerEngine."""
        self.history.append({
            "type": "scan",
            "timestamp": time.time(),
            "data": scan_result
        })
        if len(self.history) > self.window_size:
            self.history.pop(0)
        
        self._analyze()
    
    def observe_event(self, event: Dict[str, Any]) -> None:
        """Observe a telemetry event."""
        self.history.append({
            "type": "event",
            "timestamp": time.time(),
            "data": event
        })
        if len(self.history) > self.window_size:
            self.history.pop(0)
        
        self._analyze()
    
    def _analyze(self) -> None:
        if len(self.history) < 10:
            return

        # 1. Check for high error rate in recent scans
        scan_history = [h for h in self.history if h["type"] == "scan"]
        if scan_history:
            error_count = sum(1 for h in scan_history if h["data"].get("status") in ["error", "blank"])
            error_rate = error_count / len(scan_history)
            
            if error_rate > self.error_rate_threshold:
                self._trigger_anomaly(AnomalyType.HIGH_ERROR_RATE, f"Error rate: {error_rate:.2%}")
                return

        # 2. Check for OCR confidence drift
        confidences = []
        for h in scan_history:
            elements = h["data"].get("elements", [])
            if elements:
                avg_conf = sum(e["confidence"] for e in elements) / len(elements)
                confidences.append(avg_conf)
        
        if len(confidences) >= 5:
            # Compare recent average with older average
            mid = len(confidences) // 2
            recent_avg = sum(confidences[mid:]) / len(confidences[mid:])
            older_avg = sum(confidences[:mid]) / len(confidences[:mid])
            
            if older_avg - recent_avg > self.confidence_drift_threshold:
                self._trigger_anomaly(AnomalyType.OCR_CONFIDENCE_DRIFT, f"Drop from {older_avg:.2f} to {recent_avg:.2f}")
                return

        # 3. Check for increasing frequency of transient errors in events
        event_history = [h for h in self.history if h["type"] == "event"]
        if event_history:
            # Looking for "error" events that are not fatal (in a real system, we'd distinguish)
            # For now, let's just look at the rate of "error" events
            error_events = sum(1 for h in event_history if h["data"].get("event_type") == "error")
            if error_events / len(event_history) > 0.3:
                self._trigger_anomaly(AnomalyType.HIGH_EVENT_ERROR_RATE, f"Error events: {error_events}/{len(event_history)}")

    def _trigger_anomaly(self, anomaly_type: AnomalyType, detail: str) -> None:
        message = f"ANOMALY DETECTED: {anomaly_type.name} ({detail})"
        logger.warning(message)
        
        if self.alerting_manager:
            self.alerting_manager.trigger_alert(message)
            
        if self.recovery_engine:
            logger.info(f"Anomaly {anomaly_type.name} reported to recovery engine.")
            ctx = AnomalyContext(
                type=anomaly_type,
                timestamp=time.time(),
                details={"detail": detail}
            )
            self.recovery_engine.attempt_recovery(ctx)

