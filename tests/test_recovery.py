import unittest
import json
from unittest.mock import MagicMock, patch
from pathlib import Path
from src.recovery import RecoveryEngine, RecoveryAction
from src.exceptions import WindowLostError, ProcessUnresponsiveError, FatalError
from src.pipeline import Pipeline
from src.validation import ValidationEngine

class TestRecovery(unittest.TestCase):
    def setUp(self):
        self.telemetry = MagicMock()
        self.manifest = {"run_id": "test_run", "log": []}
        self.validation_engine = ValidationEngine()
        self.engine = RecoveryEngine(
            telemetry_client=self.telemetry,
            manifest=self.manifest,
            max_attempts_per_error=1,
            validation_engine=self.validation_engine
        )

    def test_recovery_action_success(self):
        mock_func = MagicMock()
        action = RecoveryAction("test", mock_func)
        success = action.execute(param="val")
        self.assertTrue(success)
        mock_func.assert_called_once_with(param="val")

    def test_recovery_action_failure(self):
        mock_func = MagicMock(side_effect=Exception("failed"))
        action = RecoveryAction("test", mock_func)
        success = action.execute(param="val")
        self.assertFalse(success)

    def test_engine_mapping_and_execution(self):
        mock_func = MagicMock()
        self.engine.add_mapping(WindowLostError, [RecoveryAction("test", mock_func)])
        
        context = {"param": "val"}
        error = WindowLostError("lost")
        
        success = self.engine.attempt_recovery(error, context)
        
        self.assertTrue(success)
        mock_func.assert_called_once_with(**context)
        self.assertIn("recovery_success", [log["event"] for log in self.manifest["log"]])

    def test_engine_max_attempts(self):
        mock_func = MagicMock()
        self.engine.add_mapping(WindowLostError, [RecoveryAction("test", mock_func)])
        
        context = {}
        error = WindowLostError("lost")
        
        # First attempt: success
        self.engine.attempt_recovery(error, context)
        # Second attempt: should exceed max_attempts_per_error=1 (history becomes 2)
        success = self.engine.attempt_recovery(error, context)
        
        self.assertFalse(success)
        self.assertEqual(self.manifest["status"], "error")
        self.assertIn("RECOVERY_ESCALATED", self.manifest["error"])

    def test_engine_no_mapping(self):
        context = {}
        error = WindowLostError("lost")
        # No mapping added
        success = self.engine.attempt_recovery(error, context)
        self.assertFalse(success)

    def test_engine_safety_lock(self):
        lock_file = Path("test_safety_mode.lock")
        lock_file.touch()
        
        engine = RecoveryEngine(
            telemetry_client=self.telemetry,
            manifest=self.manifest,
            safety_lock_path=lock_file
        )
        
        engine.add_mapping(WindowLostError, [RecoveryAction("test", MagicMock())])
        
        success = engine.attempt_recovery(WindowLostError("lost"), {})
        
        self.assertFalse(success)
        self.assertIn("recovery_blocked", [log["event"] for log in self.manifest["log"]])
        
        lock_file.unlink()

    def test_engine_validation_failure(self):
        mock_func = MagicMock()
        # Action succeeds, but validation fails
        action = RecoveryAction("test", mock_func, expected_state={"file_exists": "missing_file.txt"})
        self.engine.add_mapping(WindowLostError, [action])
        
        context = {}
        error = WindowLostError("lost")
        
        success = self.engine.attempt_recovery(error, context)
        
        self.assertFalse(success)
        self.assertIn("recovery_validation_failed", [log["event"] for log in self.manifest["log"]])

    def test_engine_circuit_breaker(self):
        mock_func = MagicMock()
        action = RecoveryAction("test", mock_func)
        self.engine.add_mapping(WindowLostError, [action])
        
        context = {}
        error = WindowLostError("lost")
        
        # Fail the action 3 times
        for _ in range(3):
            with patch.object(RecoveryAction, 'execute', return_value=False):
                self.engine.attempt_recovery(error, context)
        
        # The 4th attempt should be skipped by circuit breaker
        with patch.object(RecoveryAction, 'execute') as mocked_execute:
            success = self.engine.attempt_recovery(error, context)
            self.assertFalse(success)
            mocked_execute.assert_not_called()


class TestRecoveryIntegration(unittest.TestCase):
    def setUp(self):
        self.window_info = MagicMock()
        self.window_info.hwnd = 12345
        self.scanner = MagicMock()
        self.graph = MagicMock()
        self.walker = MagicMock()
        self.interaction = MagicMock()
        self.telemetry = MagicMock()
        self.manifest = {"run_id": "test_run", "log": []}
        self.config = {"hardening": {"retries": {"max_retries": 3, "retry_delay": 0}}}
        
        # Create pipeline with the mock components
        self.pipeline = Pipeline(
            window_info=self.window_info,
            scanner=self.scanner,
            graph=self.graph,
            walker=self.walker,
            interaction=self.interaction,
            manifest=self.manifest,
            config=self.config,
            telemetry=self.telemetry
        )
        
        # Setup default recovery action for the pipeline's engine
        self.pipeline.recovery_engine.add_mapping(
            WindowLostError,
            [RecoveryAction("focus_window", lambda window_info, **kwargs: self.window_info.hwnd)]
        )
        self.pipeline.recovery_engine.add_mapping(
            ProcessUnresponsiveError,
            [RecoveryAction("focus_window", lambda window_info, **kwargs: self.window_info.hwnd)]
        )

    @patch("src.pipeline.run_with_timeout")
    def test_pipeline_recovery_success(self, mock_run_with_timeout):
        # Simulate WindowLostError during scan
        # 1. scan fails with WindowLostError
        # 2. scan succeeds
        # 3. interact succeeds
        mock_run_with_timeout.side_effect = [
            WindowLostError("lost"),
            {"graph": {"screen_id": "1"}, "ocr_text": "test", "fingerprint": "test", "elements": []},
            {"executed": True}
        ]
        self.scanner.scan_screen.return_value = {"graph": {"screen_id": "1"}, "ocr_text": "test", "fingerprint": "test", "elements": []}
        self.walker.get_next_action.return_value = MagicMock(element_id="el1")
        self.interaction.is_safe.return_value = True

        # We need to make sure the loop doesn't run forever
        self.pipeline.max_iterations = 2

        results = self.pipeline.run()

        # Check if recovery was attempted and successful
        self.assertTrue(any(log["event"] == "recovery_success" for log in self.manifest["log"]))
        self.assertTrue(any(log["event"] == "retry" for log in self.manifest["log"]))

    @patch("src.pipeline.run_with_timeout")
    def test_pipeline_recovery_max_attempts_escalation(self, mock_run_with_timeout):
        # Simulate recurring WindowLostError
        mock_run_with_timeout.side_effect = WindowLostError("lost")
        self.interaction.is_safe.return_value = True
    
        # Configure engine for low max attempts
        self.pipeline.recovery_engine.max_attempts_per_error = 1
        self.pipeline.max_iterations = 5

        with self.assertRaises(WindowLostError):
            self.pipeline.run()

        self.assertEqual(self.manifest["status"], "error")
        # The error message in manifest["error"] will be from Pipeline.run's escalation
        self.assertIn("RETRY_EXHAUSTED_PER_TYPE", self.manifest["error"])

    @patch("src.pipeline.run_with_timeout")
    def test_pipeline_fatal_error_stops_immediately(self, mock_run_with_timeout):
        # Simulate FatalError during scan
        mock_run_with_timeout.side_effect = FatalError("fatal")
        self.interaction.is_safe.return_value = True

        with self.assertRaises(FatalError):
            self.pipeline.run()

        # Should not have any recovery logs
        self.assertFalse(any(log["event"] == "recovery_success" for log in self.manifest["log"]))
        self.assertFalse(any(log["event"] == "recovery_failed" for log in self.manifest["log"]))
        self.assertEqual(self.manifest["status"], "error")

class TestRecoveryTelemetry(unittest.TestCase):
    def setUp(self):
        self.telemetry_file = Path("test_telemetry.jsonl")
        self.suggestions_file = Path("recovery_suggestions.json")
        if self.telemetry_file.exists():
            self.telemetry_file.unlink()
        if self.suggestions_file.exists():
            self.suggestions_file.unlink()

        self.telemetry = MagicMock()
        self.engine = RecoveryEngine(telemetry_client=self.telemetry)

    def tearDown(self):
        if self.telemetry_file.exists():
            self.telemetry_file.unlink()
        if self.suggestions_file.exists():
            self.suggestions_file.unlink()

    def test_analyze_telemetry_finds_pattern(self):
        # Generate synthetic telemetry
        with open(self.telemetry_file, "w", encoding="utf-8") as f:
            # Pattern: WindowLostError with specific context -> recovered by focus_window
            for _ in range(3):
                f.write(json.dumps({
                    "event_type": "error",
                    "data": {"error_type": "WindowLostError", "context": {"window_id": 123}}
                }) + "\n")
            
            # Successful recovery for WindowLostError using focus_window
            for _ in range(2):
                f.write(json.dumps({
                    "event_type": "recovery_event",
                    "data": {"event": "success", "error_type": "WindowLostError", "action": "focus_window"}
                }) + "\n")

        self.engine.analyze_telemetry(self.telemetry_file)

        self.assertTrue(self.suggestions_file.exists())
        with open(self.suggestions_file, "r") as f:
            suggestions = json.load(f)
        
        self.assertEqual(len(suggestions), 1)
        self.assertEqual(suggestions[0]["error_type"], "WindowLostError")
        self.assertEqual(suggestions[0]["suggested_action"], "focus_window")
        self.assertEqual(suggestions[0]["context"], {"window_id": 123})

    def test_analyze_telemetry_no_pattern(self):
        # Only one error, should not trigger threshold
        with open(self.telemetry_file, "w", encoding="utf-8") as f:
            f.write(json.dumps({
                "event_type": "error",
                "data": {"error_type": "WindowLostError", "context": {"window_id": 123}}
            }) + "\n")

        self.engine.analyze_telemetry(self.telemetry_file)
        self.assertFalse(self.suggestions_file.exists())

class TestRecoveryAutomated(unittest.TestCase):
    def setUp(self):
        self.telemetry = MagicMock()
        self.manifest = {"run_id": "test_run", "log": []}
        self.suggestions_file = Path("test_suggestions.json")
        
        # Create a dummy suggestions file
        with open(self.suggestions_file, "w") as f:
            json.dump([
                {
                    "error_type": "WindowLostError",
                    "suggested_action": "focus_window",
                    "context": {"window_id": 123}
                }
            ], f)

        self.engine = RecoveryEngine(
            telemetry_client=self.telemetry,
            manifest=self.manifest,
            max_attempts_per_error=1
        )
        
        # Register stuff
        self.engine.register_exception(WindowLostError)
        self.engine.register_action("focus_window", MagicMock())

    def tearDown(self):
        if self.suggestions_file.exists():
            self.suggestions_file.unlink()

    def test_load_suggestions(self):
        self.engine.load_suggestions(self.suggestions_file)
        
        # Check if mapping was added
        actions = self.engine._action_map.get(WindowLostError)
        self.assertIsNotNone(actions)
        self.assertEqual(actions[0].name, "focus_window")
        self.assertEqual(actions[0].args, {"window_id": 123})

    def test_dry_run_mode(self):
        self.engine.load_suggestions(self.suggestions_file)
        
        context = {"window_id": 123}
        error = WindowLostError("lost")
        
        # Should not execute the action, but should return False (it just skips)
        success = self.engine.attempt_recovery(error, context, dry_run=True)
        self.assertFalse(success)

    def test_automated_audit_logging(self):
        mock_func = MagicMock()
        self.engine.register_action("focus_window", mock_func)
        self.engine.register_exception(WindowLostError)
        self.engine.load_suggestions(self.suggestions_file)
    
        context = {"window_id": 123, "run_id": "auto_run"}
        error = WindowLostError("lost")
    
        success = self.engine.attempt_recovery(error, context)
    
        self.assertTrue(success)
        self.assertTrue(mock_func.called)
        
        # Check manifest for 'automated' flag
        log_entry = next(l for l in self.manifest["log"] if l["event"] == "recovery_success")
        self.assertTrue(log_entry["automated"])
        
        # Check telemetry for 'automated' flag
        self.telemetry.emit.assert_called_once()
        args, kwargs = self.telemetry.emit.call_args
        self.assertTrue(kwargs['data']['automated'])
        self.assertEqual(kwargs['data']['event'], 'success')
