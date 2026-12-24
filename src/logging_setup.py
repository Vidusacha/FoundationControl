import logging
import re
import os
import psutil
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional
from .config import resolve_path

def log_resource_usage(logger: logging.Logger) -> None:
    """Logs current CPU and memory usage."""
    try:
        process = psutil.Process(os.getpid())
        cpu_percent = psutil.cpu_percent(interval=None)
        memory_info = process.memory_info()
        memory_mb = memory_info.rss / (1024 * 1024)
        logger.info(f"Resource Usage - CPU: {cpu_percent}% | RAM: {memory_mb:.2f} MB")
    except Exception as e:
        logger.error(f"Failed to log resource usage: {e}")

class SecretRedactorFilter(logging.Filter):
    """Filters sensitive information from log messages."""
    def __init__(self, secrets_to_redact: list[str] | None = None):
        super().__init__()
        self.secrets = secrets_to_redact or []
        # Pattern 1: key=value, key: value, etc. Captures optional quotes around key, delimiter, quotes, and value.
        self.pattern1 = re.compile(r"(?i)(['\"]?)(api_key|token|secret|password|credential|auth_token)(['\"]?)([:=]\s*)(['\"]?)([^'\"\s,]+)(['\"]?)")
        # Pattern 2: Bearer token
        self.pattern2 = re.compile(r"(?i)(bearer\s+[a-zA-Z0-9\-\._~\+\/]+=*)")

    def filter(self, record: logging.LogRecord) -> bool:
        msg = str(record.msg)
        
        # Redact explicit secrets
        for secret in self.secrets:
            if secret and secret in msg:
                msg = msg.replace(secret, "[REDACTED]")
        
        # Redact by pattern
        # Using \1\2\3\4\5[REDACTED]\7 to keep quotes and delimiter
        msg = self.pattern1.sub(r"\1\2\3\4\5[REDACTED]\7", msg)
        msg = self.pattern2.sub("[REDACTED]", msg)
            
        record.msg = msg
        return True

def log_metric(logger: logging.Logger, name: str, value: float, module: str, run_id: Optional[str] = None) -> None:
    """Logs a metric in a structured way for the MetricsCollector to parse."""
    run_id_str = f" [run_id={run_id}]" if run_id else ""
    logger.info(f"METRIC: {name}={value} [module={module}]{run_id_str}")

def get_logger(name: str, config: dict) -> logging.Logger:
    """Gets or creates a logger with appropriate handlers."""
    logger = logging.getLogger(name)
    # If already configured, return it
    if logger.handlers:
        return logger

    level_name = str(config.get("logging", {}).get("level", "INFO")).upper()
    level = getattr(logging, level_name, logging.INFO)
    logger.setLevel(level)

    hardening_cfg = config.get("hardening", {})
    max_bytes = hardening_cfg.get("log_max_bytes", 5242880)
    backup_count = hardening_cfg.get("log_backup_count", 3)

    formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")

    # Add a stream handler by default if it's a main logger
    if name == "foundationcontrol":
        stream_handler = logging.StreamHandler()
        stream_handler.setFormatter(formatter)
        # Add redactor to stream handler
        stream_handler.addFilter(SecretRedactorFilter())
        logger.addHandler(stream_handler)

    return logger

def add_rotating_file_handler(logger: logging.Logger, log_path: Path, config: dict) -> None:
    """Adds a rotating file handler to the given logger."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    
    hardening_cfg = config.get("hardening", {})
    max_bytes = hardening_cfg.get("log_max_bytes", 5242880)
    backup_count = hardening_cfg.get("log_backup_count", 3)

    handler = RotatingFileHandler(
        log_path, 
        maxBytes=max_bytes, 
        backupCount=backup_count, 
        encoding="utf-8"
    )
    handler.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(message)s"))
    # Add redactor to file handler
    handler.addFilter(SecretRedactorFilter())
    logger.addHandler(handler)

def setup_run_logger(config: dict, log_path: Path) -> logging.Logger:
    """Specialized setup for per-run logs in run_all.py."""
    logger = logging.getLogger(f"run_{log_path.stem}")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    
    add_rotating_file_handler(logger, log_path, config)
    
    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    # Add redactor to stream handler
    stream_handler.addFilter(SecretRedactorFilter())
    logger.addHandler(stream_handler)
    
    return logger
