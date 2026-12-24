"""Simple notification system for critical failures."""
import logging
from pathlib import Path
from datetime import datetime
from typing import Any

logger = logging.getLogger(__name__)

class NotificationManager:
    def __init__(self, notifications_dir: Path):
        self.notifications_dir = notifications_dir
        self.notifications_dir.mkdir(parents=True, exist_ok=True)

    def notify_critical(self, run_id: str, error_msg: str, context: dict[str, Any] | None = None) -> None:
        """Writes a critical error notification to a file."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_name = f"CRITICAL_{run_id}_{timestamp}.txt"
        file_path = self.notifications_dir / file_name

        content = [
            f"CRITICAL ERROR NOTIFICATION",
            f"Timestamp: {datetime.now().isoformat()}",
            f"Run ID: {run_id}",
            f"Error: {error_msg}",
            "",
            "Context:",
        ]

        if context:
            import json
            content.append(json.dumps(context, ensure_ascii=False, indent=2))
        else:
            content.append("No additional context provided.")

        try:
            file_path.write_text("\n".join(content), encoding="utf-8")
            logger.info("Critical notification written to %s", file_path)
        except Exception as e:
            logger.error("Failed to write critical notification: %s", e)

    def notify_info(self, message: str) -> None:
        """Writes an informational notification."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_name = f"INFO_{timestamp}.txt"
        file_path = self.notifications_dir / file_name
        try:
            file_path.write_text(f"[{datetime.now().isoformat()}] {message}", encoding="utf-8")
        except Exception as e:
            logger.error("Failed to write info notification: %s", e)
