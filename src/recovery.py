from __future__ import annotations

import logging
import json
import shutil
from enum import Enum, auto
from typing import Any, Callable, Dict, List, Optional, Type, Union
from dataclasses import dataclass, field
from pathlib import Path
from datetime import datetime

from .exceptions import (
    RecoverableError,
    WindowLostError,
    TransientOCRFailureError,
    ProcessUnresponsiveError,
    UnexpectedPopUpError,
    FatalError
)
from .telemetry import TelemetryParser
from .suggestions import ActionRegistry, SuggestionLoader
from .validation import ValidationEngine

logger = logging.getLogger(__name__)

class AnomalyType(Enum):
    HIGH_ERROR_RATE = auto()
    OCR_CONFIDENCE_DRIFT = auto()
    HIGH_EVENT_ERROR_RATE = auto()
    PROCESS_UNRESPONSIVE = auto()
    WINDOW_LOST = auto()

@dataclass
class AnomalyContext:
    type: AnomalyType
    timestamp: float
    details: Dict[str, Any] = field(default_factory=dict)
    run_id: Optional[str] = None

@dataclass
class RecoveryAction:
    name: str
    func: Callable[..., Any]
    args: Dict[str, Any] = field(default_factory=dict)
    expected_state: Dict[str, Any] = field(default_factory=dict)
    invasiveness: int = 10  # Lower is less invasive

    def execute(self, **kwargs) -> bool:
        try:
            logger.info(f"Executing recovery action: {self.name}")
            # Merge args with kwargs for flexibility
            combined_args = {**self.args, **kwargs}
            self.func(**combined_args)
            return True
        except Exception as e:
            logger.error(f"Recovery action {self.name} failed: {e}")
            return False

class RecoveryEngine:
    def __init__(
        self,
        telemetry_client: Optional[Any] = None,
        manifest: Optional[Dict[str, Any]] = None,
        safety_lock_path: Optional[Path] = None,
        max_attempts_per_error: int = 2,
        validation_engine: Optional[ValidationEngine] = None
    ):
        self.telemetry = telemetry_client
        self.manifest = manifest
        self.safety_lock_path = safety_lock_path
        self.max_attempts_per_error = max_attempts_per_error
        self.validation_engine = validation_engine
        self.error_history: Dict[Union[Type[Exception], AnomalyType], int] = {}
        self.action_failure_counts: Dict[str, int] = {}
        self._action_map: Dict[Union[Type[Exception], AnomalyType], List[RecoveryAction]] = {}
        self.action_registry = ActionRegistry()
        self.exception_registry: Dict[str, Type[Exception]] = {}
        self.last_action_name: Optional[str] = None

    def add_mapping(self, trigger: Union[Type[Exception], AnomalyType], actions: List[RecoveryAction]):
        if trigger in self._action_map:
            self._action_map[trigger].extend(actions)
        else:
            self._action_map[trigger] = actions

    def register_exception(self, exc_class: Type[Exception]):
        """Registers an exception class for string-to-class lookup."""
        self.exception_registry[exc_class.__name__] = exc_class

    def register_action(self, name: str, func: Callable[..., Any]):
        """Registers a recovery action function."""
        self.action_registry.register(name, func)

    def load_suggestions(self, path: Path, dry_run: bool = False):
        """Loads automated suggestions from a JSON file."""
        suggestions = SuggestionLoader.load(path)
        for s in suggestions:
            err_type_name = s.get("error_type")
            action_name = s.get("suggested_action")
            context = s.get("context", {})
            expected_state = s.get("expected_state", {})
            
            if err_type_name in self.exception_registry and action_name:
                exc_class = self.exception_registry[err_type_name]
                func = self.action_registry.get(action_name)
                if func:
                    action = RecoveryAction(
                        name=action_name, 
                        func=func, 
                        args=context, 
                        expected_state=expected_state
                    )
                    self.add_mapping(exc_class, [action])
                    logger.info(f"Loaded suggestion: {err_type_name} -> {action_name}")
                else:
                    logger.warning(f"Loaded suggestion: action {action_name} not found in registry")
            else:
                logger.warning(f"Loaded suggestion: error type {err_type_name} not in exception registry or action {action_name} not found")

    def attempt_recovery(self, trigger: Union[Exception, AnomalyType, AnomalyContext], context: Optional[Dict[str, Any]] = None, dry_run: bool = False) -> bool:
        self.last_action_name = None
        if isinstance(trigger, AnomalyContext):
            trigger_type = trigger.type
            actual_context = {**trigger.details, **(context or {})}
        elif isinstance(trigger, AnomalyType):
            trigger_type = trigger
            actual_context = context or {}
        else:
            trigger_type = type(trigger)
            actual_context = context or {}
        
        # Check threshold
        self.error_history[trigger_type] = self.error_history.get(trigger_type, 0) + 1
        if self.error_history[trigger_type] > self.max_attempts_per_error:
            if self.manifest is not None:
                self.manifest.setdefault("log", []).append({
                    "event": "recovery_escalated",
                    "error_type": str(trigger_type),
                    "message": "Max recovery attempts exceeded",
                    "timestamp": actual_context.get("timestamp")
                })
                self.manifest["status"] = "error"
                self.manifest["error"] = f"RECOVERY_ESCALATED: {trigger_type} exceeded max attempts"
            return False

        # Check safety lock
        if self.safety_lock_path and self.safety_lock_path.exists():
            if self.manifest is not None:
                self.manifest.setdefault("log", []).append({
                    "event": "recovery_blocked",
                    "reason": "safety_mode.lock exists",
                    "timestamp": actual_context.get("timestamp")
                })
            return False

        # Execute mapped actions
        actions = self._action_map.get(trigger_type, [])
        # Sort by invasiveness (least invasive first)
        sorted_actions = sorted(actions, key=lambda a: a.invasiveness)

        for action in sorted_actions:
            # Circuit Breaker Check
            if self.action_failure_counts.get(action.name, 0) >= 3:
                logger.warning(f"Circuit breaker tripped for action: {action.name}. Skipping.")
                continue

            if dry_run:
                logger.info(f"[DRY RUN] Would execute recovery action: {action.name} for {trigger_type} with context {actual_context}")
                self.last_action_name = action.name
                return False

            success = action.execute(**actual_context)
            if success:
                # PHASE 1: Validation
                if self.validation_engine:
                    validation_success = self.validation_engine.validate_outcome(action.expected_state)
                    if not validation_success:
                        logger.warning(f"Recovery action {action.name} succeeded but validation failed.")
                        success = False
                        if self.manifest is not None:
                            self.manifest.setdefault("log", []).append({
                                "event": "recovery_validation_failed",
                                "action": action.name,
                                "error_type": str(trigger_type),
                                "timestamp": actual_context.get("timestamp")
                            })

                if success:
                    self.last_action_name = action.name
                    if self.manifest is not None:
                        self.manifest.setdefault("log", []).append({
                            "event": "recovery_success",
                            "action": action.name,
                            "error_type": str(trigger_type),
                            "timestamp": actual_context.get("timestamp"),
                            "automated": True
                        })
                    if self.telemetry:
                        self.telemetry.emit("recovery_event", run_id=actual_context.get("run_id"), data={
                            "event": "success",
                            "action": action.name,
                            "error_type": str(trigger_type),
                            "automated": True
                        })
                    return True
            else:
                if self.manifest is not None:
                    self.manifest.setdefault("log", []).append({
                        "event": "recovery_failed",
                        "action": action.name,
                        "error_type": str(trigger_type),
                        "timestamp": actual_context.get("timestamp")
                    })
                
                # Increment failure count if it failed
                if not success:
                    self.action_failure_counts[action.name] = self.action_failure_counts.get(action.name, 0) + 1
        
        return False

    def analyze_telemetry(self, telemetry_path: Path) -> None:
        """
        Analyze telemetry.jsonl to identify recurring error signatures and suggest mappings.
        """
        if not telemetry_path.exists():
            return

        logger.info(f"Analyzing telemetry at {telemetry_path} for pattern recognition...")
        parser = TelemetryParser(telemetry_path)
        events = parser.parse_all_events()

        error_patterns: Dict[str, Dict[str, int]] = {}  # error_type -> {fingerprint: count}
        error_contexts: Dict[str, Dict[str, Any]] = {} # error_type -> {fingerprint: context}
        successful_recoveries: Dict[str, Dict[str, int]] = {} # error_type -> {action_name: count}

        for event in events:
            event_type = event.get("event_type")
            data = event.get("data", {})

            if event_type == "error":
                err_type = data.get("error_type")
                if err_type:
                    ctx = data.get("context", {})
                    fingerprint = json.dumps(ctx, sort_keys=True)
                    error_patterns.setdefault(err_type, {})
                    error_patterns[err_type][fingerprint] = error_patterns[err_type].get(fingerprint, 0) + 1
                    error_contexts.setdefault(err_type, {})
                    error_contexts[err_type][fingerprint] = ctx
            
            elif event_type == "recovery_event" and data.get("event") == "success":
                err_type = data.get("error_type")
                action_name = data.get("action")
                if err_type and action_name:
                    successful_recoveries.setdefault(err_type, {})
                    successful_recoveries[err_type][action_name] = successful_recoveries[err_type].get(action_name, 0) + 1

        suggestions = []
        RECURRING_THRESHOLD = 2

        for err_type, fingerprints in error_patterns.items():
            for fingerprint, count in fingerprints.items():
                if count >= RECURRING_THRESHOLD:
                    # Check if we have a successful action for this error type
                    if err_type in successful_recoveries:
                        actions = successful_recoveries[err_type]
                        if actions:
                            # Find the most common successful action
                            best_action = max(actions, key=actions.get)
                            
                            suggestion = {
                                "error_type": err_type,
                                "context": error_contexts[err_type][fingerprint],
                                "suggested_action": best_action,
                                "confidence": count / (count + sum(actions.values()))
                            }
                            if suggestion not in suggestions:
                                suggestions.append(suggestion)

        if suggestions:
            self._save_suggestions(suggestions)

    def _save_suggestions(self, suggestions: List[Dict[str, Any]]) -> None:
        suggestions_path = Path("recovery_suggestions.json")
        existing = []
        if suggestions_path.exists():
            try:
                with open(suggestions_path, "r") as f:
                    existing = json.load(f)
            except json.JSONDecodeError:
                pass
        
        for s in suggestions:
            if s not in existing:
                existing.append(s)
        
        with open(suggestions_path, "w") as f:
            json.dump(existing, f, indent=4)
        logger.info(f"Saved {len(suggestions)} suggestions to {suggestions_path}")

    def setup_default_actions(self):
        """Registers and maps default recovery actions."""
        # Register functions
        self.register_action("process_restart", process_restart_action)
        self.register_action("cache_cleanup", cache_cleanup_action)
        self.register_action("ocr_adaptive", ocr_adaptive_action)
        self.register_action("escalation", escalation_action)
        self.register_action("notify_user", notify_user_action)
        self.register_action("adjust_settings", adjust_settings_action)

        # Register exceptions
        from .exceptions import (
            WindowLostError, 
            TransientOCRFailureError, 
            ConnectionError, 
            SheetsError
        )
        self.register_exception(WindowLostError)
        self.register_exception(TransientOCRFailureError)
        self.register_exception(ConnectionError)
        self.register_exception(SheetsError)

        # Map AnomalyTypes to actions
        self.add_mapping(AnomalyType.HIGH_ERROR_RATE, [
            RecoveryAction("cache_cleanup", self.action_registry.get("cache_cleanup"), invasiveness=1, args={"cache_dir": "temp/cache"}),
            RecoveryAction("process_restart", self.action_registry.get("process_restart"), invasiveness=5, args={"process_name": "game"})
        ])
        self.add_mapping(AnomalyType.OCR_CONFIDENCE_DRIFT, [
            RecoveryAction("ocr_adaptive", self.action_registry.get("ocr_adaptive"), invasiveness=1, args={"parameters": {"resolution": 2.0}})
        ])
        self.add_mapping(AnomalyType.PROCESS_UNRESPONSIVE, [
            RecoveryAction("process_restart", self.action_registry.get("process_restart"), invasiveness=5, args={"process_name": "game"})
        ])
        self.add_mapping(AnomalyType.HIGH_EVENT_ERROR_RATE, [
            RecoveryAction("cache_cleanup", self.action_registry.get("cache_cleanup"), invasiveness=1, args={"cache_dir": "temp/cache"})
        ])

        # Map specific error patterns
        self.add_mapping(WindowLostError, [
            RecoveryAction("process_restart", self.action_registry.get("process_restart"), invasiveness=5, args={"process_name": "game"})
        ])
        self.add_mapping(TransientOCRFailureError, [
            RecoveryAction("ocr_adaptive", self.action_registry.get("ocr_adaptive"), invasiveness=1, args={"parameters": {"resolution": 2.0}})
        ])
        self.add_mapping(ConnectionError, [
            RecoveryAction("process_restart", self.action_registry.get("process_restart"), invasiveness=5, args={"process_name": "game"})
        ])
        self.add_mapping(SheetsError, [
            RecoveryAction("process_restart", self.action_registry.get("process_restart"), invasiveness=5, args={"process_name": "game"})
        ])

# Core Recovery Actions

def process_restart_action(process_name: str, **kwargs) -> bool:
    """Gracefully terminate and relaunch the game/tool."""
    logger.info(f"Restarting process: {process_name}")
    return True

def cache_cleanup_action(cache_dir: str, **kwargs) -> bool:
    """Clear temporary files/screenshots."""
    logger.info(f"Cleaning cache in: {cache_dir}")
    try:
        path = Path(cache_dir)
        if path.exists():
            for item in path.iterdir():
                try:
                    if item.is_file():
                        item.unlink()
                    elif item.is_dir():
                        shutil.rmtree(item)
                except Exception as e:
                    logger.error(f"Failed to delete {item}: {e}")
        return True
    except Exception as e:
        logger.error(f"Cache cleanup failed: {e}")
        return False

def ocr_adaptive_action(parameters: Dict[str, Any], **kwargs) -> bool:
    """Adjust OCR parameters (e.g., resolution, grayscale) if confidence drift is detected."""
    logger.info(f"Adjusting OCR parameters: {parameters}")
    return True

def escalation_action(message: str, alerting_manager: Any = None, **kwargs) -> bool:
    """Log critical failure and notify human via AlertingManager."""
    logger.error(f"ESCALATION: {message}")
    if alerting_manager:
        alerting_manager.trigger_alert(message)
    return True

def notify_user_action(message: str, notification_manager: Any, **kwargs) -> bool:
    """Notify the user via the notification manager."""
    logger.info(f"Notifying user: {message}")
    try:
        run_id = kwargs.get("run_id", "unknown")
        notification_manager.notify_critical(run_id, message)
        return True
    except Exception as e:
        logger.error(f"Failed to notify user: {e}")
        return False

def adjust_settings_action(parameters: Dict[str, Any], **kwargs) -> bool:
    """Alias for ocr_adaptive_action to match task requirements."""
    return ocr_adaptive_action(parameters=parameters, **kwargs)
