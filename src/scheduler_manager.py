import sys
import subprocess
import threading
import csv
import io
from pathlib import Path
from typing import Any, List, Optional

from .notifications import NotificationManager
from .config import resolve_path, PROJECT_ROOT

class SchedulerManager:
    """Manages Windows Scheduled Tasks using schtasks.exe."""

    def __init__(self, config: dict, log_path: Optional[Path] = None):
        self.config = config
        self.log_path = log_path or Path("logs/scheduler.log")
        self._lock = threading.Lock()
        from .logging_setup import get_logger, add_rotating_file_handler
        self.logger = get_logger("scheduler", config)
        add_rotating_file_handler(self.logger, self.log_path, config)

        # Notifications
        notif_cfg = config.get("notifications", {})
        self.notif_manager = None
        if notif_cfg.get("enabled", True):
            notif_dir = resolve_path(notif_cfg.get("dir", "data/notifications"))
            self.notif_manager = NotificationManager(notif_dir)

    def _run_command(self, args: List[str], timeout: Optional[float] = None) -> subprocess.CompletedProcess:
        """Internal helper to run schtasks commands."""
        with self._lock:
            try:
                result = subprocess.run(
                    args,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    check=False,
                    timeout=timeout
                )
                if result.returncode != 0:
                    self.logger.error(f"Command failed: {' '.join(args)} | Error: {result.stderr.strip()}")
                return result
            except subprocess.TimeoutExpired as e:
                self.logger.error(f"Command timed out: {' '.join(args)} | Error: {str(e)}")
                if self.notif_manager:
                    self.notif_manager.notify_critical("scheduler", f"Command timed out: {' '.join(args)}", {"error": str(e)})
                raise
            except Exception as e:
                self.logger.error(f"Exception running command: {' '.join(args)} | Error: {str(e)}")
                if self.notif_manager:
                    self.notif_manager.notify_critical("scheduler", f"Exception running command: {' '.join(args)}", {"error": str(e)})
                raise

    def create_task(
        self,
        task_name: str,
        command: str,
        schedule_type: str = "HOURLY",
        frequency_hours: Optional[int] = None,
        start_time: str = "09:00",
        timeout: Optional[float] = None,
        interactive: bool = False
    ) -> bool:
        """
        Creates a scheduled task in Windows.
        
        Args:
            task_name: Name of the task.
            command: Command to execute.
            schedule_type: 'HOURLY', 'DAILY', or 'ONLOGON'.
            frequency_hours: If HOURLY, how many hours between runs.
            start_time: HH:MM format.
            timeout: Optional timeout for the command execution.
            interactive: If True, adds /it to allow interactive desktop access.
        """
        quoted_command = f'"{command}"'
        
        if schedule_type == "ONLOGON":
            args = ["schtasks", "/create", "/tn", task_name, "/tr", quoted_command, "/sc", "ONLOGON", "/f"]
        elif schedule_type == "DAILY":
            args = ["schtasks", "/create", "/tn", task_name, "/tr", quoted_command, "/sc", "DAILY", "/st", start_time, "/f"]
        else:  # Default to HOURLY
            freq = frequency_hours if frequency_hours is not None else 4
            args = ["schtasks", "/create", "/tn", task_name, "/tr", quoted_command, "/sc", "HOURLY", "/mo", str(freq), "/st", start_time, "/f"]
        
        if interactive:
            args.append("/it")
            
        try:
            result = self._run_command(args, timeout=timeout)
            if result.returncode == 0:
                self.logger.info(f"Successfully created task: {task_name} ({schedule_type}, interactive={interactive})")
                return True
        except Exception as e:
            self.logger.error(f"Failed to create task {task_name}: {e}")
        return False

    def create_task_by_frequency(
        self,
        task_name: str,
        command: str,
        frequency_per_day: int,
        start_time: str = "09:00",
        timeout: Optional[float] = None,
        interactive: bool = False
    ) -> bool:
        """
        Creates a task that runs N times a day.
        
        Args:
            task_name: Name of the task.
            command: Command to execute.
            frequency_per_day: 1, 2, or 4.
            start_time: HH:MM format.
            timeout: Optional timeout for the command execution.
            interactive: If True, adds /it to allow interactive desktop access.
        """
        if frequency_per_day == 1:
            return self.create_task(task_name, command, schedule_type="DAILY", start_time=start_time, timeout=timeout, interactive=interactive)
        elif frequency_per_day == 2:
            return self.create_task(task_name, command, schedule_type="HOURLY", frequency_hours=12, start_time=start_time, timeout=timeout, interactive=interactive)
        elif frequency_per_day == 4:
            return self.create_task(task_name, command, schedule_type="HOURLY", frequency_hours=6, start_time=start_time, timeout=timeout, interactive=interactive)
        else:
            self.logger.error(f"Invalid frequency_per_day: {frequency_per_day}")
            return False

    def create_task_on_login(self, task_name: str, command: str, timeout: Optional[float] = None, interactive: bool = False) -> bool:
        """Creates a task that runs on system login."""
        return self.create_task(task_name, command, schedule_type="ONLOGON", timeout=timeout, interactive=interactive)

    def create_handoff_task(
        self,
        task_name: str,
        engine_path: Path,
        frequency_per_day: Optional[int] = None,
        on_login: bool = False,
        start_time: str = "09:00",
        timeout: Optional[float] = None,
        interactive: bool = True,
        **kwargs: Any
    ) -> bool:
        """
        Creates a scheduled task specifically for handoff_engine.py.
        
        Args:
            task_name: Name of the scheduled task.
            engine_path: Path to handoff_engine.py.
            frequency_per_day: 1, 2, or 4.
            on_login: If True, runs on system login.
            start_time: Start time (HH:MM).
            timeout: Optional timeout for the command execution.
            interactive: If True, adds /it to allow interactive desktop access.
            **kwargs: Arguments for handoff_engine.py.
        """
        cmd_parts = [sys.executable, str(engine_path.resolve())]
        
        for key, value in kwargs.items():
            flag = f"--{key.replace('_', '-')}"
            if isinstance(value, bool):
                if value:
                    cmd_parts.append(flag)
            elif value is not None:
                cmd_parts.append(flag)
                val_str = str(value)
                if " " in val_str:
                    cmd_parts.append(f'"{val_str}"')
                else:
                    cmd_parts.append(val_str)
        
        command = " ".join(cmd_parts)
        
        if on_login:
            return self.create_task_on_login(task_name, command, timeout=timeout, interactive=interactive)
        elif frequency_per_day:
            return self.create_task_by_frequency(task_name, command, frequency_per_day, start_time, timeout, interactive=interactive)
        else:
            return self.create_task(task_name, command, schedule_type="HOURLY", frequency_hours=6, start_time=start_time, timeout=timeout, interactive=interactive)

    def create_pipeline_task(
        self,
        task_name: str,
        frequency_per_day: Optional[int] = None,
        on_login: bool = False,
        start_time: str = "09:00",
        timeout: Optional[float] = None,
        python_executable: Optional[str] = None,
        interactive: bool = True
    ) -> bool:
        """Creates a scheduled task specifically for the run_all pipeline."""
        import sys
        py_exe = python_executable if python_executable else sys.executable
        cmd_parts = [py_exe, "-m", "src.run_all"]
        command = " ".join(cmd_parts)

        if on_login:
            return self.create_task_on_login(task_name, command, timeout=timeout, interactive=interactive)
        elif frequency_per_day:
            return self.create_task_by_frequency(task_name, command, frequency_per_day, start_time, timeout, interactive=interactive)
        else:
            return self.create_task(task_name, command, schedule_type="HOURLY", frequency_hours=6, start_time=start_time, timeout=timeout, interactive=interactive)

    def delete_task(self, task_name: str, timeout: Optional[float] = None) -> bool:
        """Deletes a scheduled task."""
        args = ["schtasks", "/delete", "/tn", task_name, "/f"]
        try:
            result = self._run_command(args, timeout=timeout)
            if result.returncode == 0:
                self.logger.info(f"Successfully deleted task: {task_name}")
                return True
        except Exception as e:
            self.logger.error(f"Failed to delete task {task_name}: {e}")
        return False

    def list_tasks(self, timeout: Optional[float] = None) -> List[str]:
        """Returns a list of all scheduled task names."""
        args = ["schtasks", "/query", "/fo", "CSV", "/nh"]
        try:
            result = self._run_command(args, timeout=timeout)
            tasks = []
            if result.returncode == 0:
                f = io.StringIO(result.stdout.strip())
                reader = csv.reader(f)
                for row in reader:
                    if row:
                        tasks.append(row[0].strip())
            return tasks
        except Exception as e:
            self.logger.error(f"Failed to list tasks: {e}")
            return []

    def ensure_health_check_task(self, timeout: Optional[float] = None) -> bool:
        """Ensures a periodic health check task is scheduled if enabled in config."""
        if not self.config.get("scheduling", {}).get("enable_health_checks", True):
            return True

        task_name = "FoundationControl_Health_Check"
        tasks = self.list_tasks()
        if task_name in tasks:
            return True

        import sys
        cmd = f'{sys.executable} "{PROJECT_ROOT / "src" / "foundation_ctl.py"}" health'
        self.logger.info(f"Scheduling health check task: {task_name}")
        return self.create_task_by_frequency(task_name, cmd, frequency_per_day=1, timeout=timeout)

    def create_audit_task(
        self,
        task_name: str,
        frequency_per_day: int,
        start_time: str = "09:00",
        timeout: Optional[float] = None,
        interactive: bool = True
    ) -> bool:
        """Creates a scheduled task specifically for the system audit."""
        import sys
        from .config import PROJECT_ROOT
        cmd = f'{sys.executable} "{PROJECT_ROOT / "src" / "foundation_ctl.py"}" audit'
        
        if frequency_per_day == 1:
            return self.create_task(task_name, cmd, schedule_type="DAILY", start_time=start_time, timeout=timeout, interactive=interactive)
        elif frequency_per_day == 2:
            return self.create_task(task_name, cmd, schedule_type="HOURLY", frequency_hours=12, start_time=start_time, timeout=timeout, interactive=interactive)
        elif frequency_per_day == 4:
            return self.create_task(task_name, cmd, schedule_type="HOURLY", frequency_hours=6, start_time=start_time, timeout=timeout, interactive=interactive)
        else:
            self.logger.error(f"Invalid frequency_per_day: {frequency_per_day}")
            return False

    def run_now(self, task_name: str, timeout: Optional[float] = None) -> bool:
        """Immediately triggers a scheduled task."""
        args = ["schtasks", "/run", "/tn", task_name]
        try:
            result = self._run_command(args, timeout=timeout)
            if result.returncode == 0:
                self.logger.info(f"Triggered task now: {task_name}")
                return True
        except Exception as e:
            self.logger.error(f"Failed to run task {task_name} now: {e}")
        return False
