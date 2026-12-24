from __future__ import annotations

import logging
import psutil
import os
from pathlib import Path
from typing import Any, Dict, Optional, Union

logger = logging.getLogger(__name__)

class ValidationEngine:
    """
    Engine to verify the system state after a recovery action.
    """

    def __init__(self):
        logger.info("Initializing ValidationEngine")

    def check_process_running(self, process_name: str) -> bool:
        """Checks if a process with the given name is running."""
        for proc in psutil.process_iter(['name']):
            try:
                if process_name.lower() in proc.info['name'].lower():
                    return True
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
        return False

    def check_file_exists(self, file_path: Union[str, Path]) -> bool:
        """Checks if a file exists at the given path."""
        return os.path.exists(str(file_path))

    def check_directory_exists(self, dir_path: Union[str, Path]) -> bool:
        """Checks if a directory exists at the given path."""
        return os.path.isdir(str(dir_path))

    def validate_outcome(self, expected_state: Dict[str, Any]) -> bool:
        """
        Validates the system state against the expected state.
        
        expected_state can contain:
        - 'process_running': str (process name)
        - 'file_exists': str/Path (file path)
        - 'directory_exists': str/Path (directory path)
        - 'process_not_running': str (process name)
        """
        if not expected_state:
            # If no expected state is provided, we assume success if the action itself didn't raise an exception.
            return True

        logger.info(f"Validating outcome with expected state: {expected_state}")

        for key, value in expected_state.items():
            if key == 'process_running':
                if not self.check_process_running(value):
                    logger.warning(f"Validation failed: Process '{value}' is not running.")
                    return False
            elif key == 'process_not_running':
                if self.check_process_running(value):
                    logger.warning(f"Validation failed: Process '{value}' is still running.")
                    return False
            elif key == 'file_exists':
                if not self.check_file_exists(value):
                    logger.warning(f"Validation failed: File '{value}' does not exist.")
                    return False
            elif key == 'directory_exists':
                if not self.check_directory_exists(value):
                    logger.warning(f"Validation failed: Directory '{value}' does not exist.")
                    return False
            else:
                logger.warning(f"Validation: Unknown expected state key '{key}'. Skipping.")
        
        logger.info("Validation successful.")
        return True
