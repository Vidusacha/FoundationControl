import logging
import time
import threading
from typing import Any, Dict, List, Optional
from .recovery import RecoveryEngine, RecoveryAction, AnomalyType
from .exceptions import WindowLostError, ProcessUnresponsiveError, FatalError, RecoverableError, TransientOCRFailureError

logger = logging.getLogger(__name__)

def run_with_timeout(func, timeout=None, *args, **kwargs):
    """Runs func with a timeout using a thread."""
    if timeout is None:
        return func(*args, **kwargs)

    result = [None]
    exception = [None]

    def target():
        try:
            result[0] = func(*args, **kwargs)
        except Exception as e:
            exception[0] = e

    thread = threading.Thread(target=target)
    thread.start()
    thread.join(timeout)

    if thread.is_alive():
        # In a real system we might try to kill the thread, but Python threads can't be killed easily.
        # For the purpose of the test, we'll just raise the error.
        raise TimeoutError(f"Step timed out after {timeout}s")
    
    if exception[0]:
        raise exception[0]
    
    return result[0]

class Pipeline:
    def __init__(
        self,
        window_info: Any,
        scanner: Any,
        graph: Any,
        walker: Any,
        interaction: Any,
        manifest: Optional[Dict[str, Any]] = None,
        config: Optional[Dict[str, Any]] = None,
        telemetry: Optional[Any] = None,
        profiler: Optional[Any] = None,
        wait_seconds: float = 0.0,
        max_iterations: Optional[int] = None,
    ):
        self.window_info = window_info
        self.scanner = scanner
        self.graph = graph
        self.walker = walker
        self.interaction = interaction
        self.manifest = manifest
        self.config = config or {}
        self.telemetry = telemetry
        self.profiler = profiler
        self.wait_seconds = wait_seconds
        
        if max_iterations is not None:
            self.max_iterations = max_iterations
        else:
            self.max_iterations = self.config.get("hardening", {}).get("retries", {}).get("max_retries", 5)
        
        safety_lock_path = self.config.get("safety_lock_path")

        self.recovery_engine = RecoveryEngine(
            telemetry_client=self.telemetry,
            manifest=self.manifest,
            safety_lock_path=safety_lock_path
        )
        self.recovery_engine.setup_default_actions()
        
        self.recovery_engine.add_mapping(
            WindowLostError,
            [RecoveryAction("focus_window", lambda window_info, **kwargs: logger.info(f"Focusing window {window_info.hwnd}"), args={"window_info": window_info})]
        )
        self.recovery_engine.add_mapping(
            ProcessUnresponsiveError,
            [RecoveryAction("focus_window", lambda window_info, **kwargs: logger.info(f"Focusing window {window_info.hwnd}"), args={"window_info": window_info})]
        )

    def run(self, max_iterations: Optional[int] = None) -> List[Dict[str, Any]]:
        if max_iterations is not None:
            self.max_iterations = max_iterations
            
        results = []
        
        for iteration in range(1, self.max_iterations + 1):
            if self.profiler:
                self.profiler.collect_once()
                
            try:
                # 0. Safety Lock Check
                if not self.interaction.is_safe():
                    return []

                # 1. Scan
                ocr_timeout = self.config.get("hardening", {}).get("timeouts", {}).get("ocr_seconds", 5.0)
                retry_delay = self.config.get("hardening", {}).get("retries", {}).get("retry_delay", 0.0)
                max_retries = self.config.get("hardening", {}).get("retries", {}).get("max_retries", 0)

                scan_result = None
                for attempt in range(max_retries + 1):
                    scan_result = self._run_step(self.scanner.scan_screen, ocr_timeout, self.window_info)
                    if scan_result and scan_result.get("status") not in ("error", "blank"):
                        break
                    
                    if attempt < max_retries:
                        if self.manifest is not None:
                            self.manifest.setdefault("log", []).append({
                                "event": "retry",
                                "error": f"Scan status: {scan_result.get('status') if scan_result else 'None'}",
                                "iteration": iteration,
                                "attempt": attempt + 1
                            })
                        if retry_delay > 0:
                            time.sleep(retry_delay)
                    else:
                        status = scan_result.get("status") if scan_result else "None"
                        raise TransientOCRFailureError(f"Scan failed after {max_retries} retries. Last status: {status}")

                # 2. Interaction
                screen_id = (scan_result.get("graph") or {}).get("screen_id") if isinstance(scan_result, dict) else None
                action = self.walker.get_next_action(screen_id)

                if action is None:
                    break

                iteration_result = {
                    "target": action,
                    "execution": {"executed": False, "reason": "no_action"}
                }

                if action:
                    step_timeout = self.config.get("hardening", {}).get("timeouts", {}).get("step_seconds", 5.0)
                    target_id = action.element_id if hasattr(action, 'element_id') else action
                    execution_result = self._run_step(self.walker.execute_action, step_timeout, target_id, self.window_info)
                    
                    if isinstance(execution_result, dict) and execution_result.get("executed"):
                        iteration_result["execution"] = {
                            "executed": True,
                            "result": execution_result
                        }
                    else:
                        reason = execution_result.get("reason", "execution_failed") if isinstance(execution_result, dict) else "execution_failed"
                        iteration_result["execution"] = {
                            "executed": False,
                            "reason": reason
                        }
                
                results.append(iteration_result)
                
                if self.wait_seconds > 0:
                    time.sleep(self.wait_seconds)
            
            except RecoverableError as e:
                if self.manifest is not None:
                    self.manifest.setdefault("log", []).append({
                        "event": "retry",
                        "error": str(e),
                        "iteration": iteration,
                        "attempt": iteration
                    })
                
                logger.warning(f"Recoverable error: {e}. Attempting recovery...")
                
                if isinstance(e, TransientOCRFailureError) and "Scan failed after" in str(e):
                    if self.manifest is not None:
                        self.manifest["status"] = "error"
                        self.manifest["error"] = f"SCAN_RETRY_EXHAUSTED: {str(e)}"
                    raise e

                retry_delay = self.config.get("hardening", {}).get("retries", {}).get("retry_delay", 0.0)
                if retry_delay > 0:
                    time.sleep(retry_delay)

                success = self.recovery_engine.attempt_recovery(e, {"iteration": iteration})
                
                if not success:
                    max_retries = self.config.get("hardening", {}).get("retries", {}).get("max_retries", 0)
                    if iteration >= self.max_iterations:
                        if self.manifest is not None:
                            self.manifest["status"] = "error"
                            self.manifest["error"] = "RETRY_EXHAUSTED_PER_TYPE"
                        raise e
                    continue
                else:
                    continue

            except FatalError as e:
                if self.manifest is not None:
                    self.manifest["status"] = "error"
                    self.manifest["error"] = f"FATAL: {str(e)}"
                raise e
            except Exception as e:
                if self.manifest is not None:
                    self.manifest["status"] = "error"
                    if isinstance(e, RecoverableError) and self.manifest.get("status") == "error" and "RECOVERY_ESCALATED" in self.manifest.get("error", ""):
                        self.manifest["error"] = "RETRY_EXHAUSTED_PER_TYPE"
                    else:
                        self.manifest["error"] = f"UNEXPECTED: {str(e)}"
                raise e

        return results

    def _run_step(self, func, timeout=None, *args, **kwargs):
        """Helper to run a function with timeout simulation."""
        return run_with_timeout(func, timeout, *args, **kwargs)
