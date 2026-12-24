import os
import time
import logging
from pathlib import Path

from src.config import load_config
from src.logging_setup import get_logger, add_rotating_file_handler

config = load_config()
TASK_DIR = Path(config.get("tasks", {}).get("dir", "tasks"))
LOG_FILE = TASK_DIR / "watcher_log.txt"

logger = get_logger("watcher", config)
add_rotating_file_handler(logger, LOG_FILE, config)

def log(message):
    logger.info(message)
    print(message)

def monitor():
    if not TASK_DIR.exists():
        print(f"Error: {TASK_DIR} does not exist.")
        return

    print(f"Watcher started on {TASK_DIR}")
    log(f"Watcher started. Monitoring {TASK_DIR}")
    
    known_files = set(os.listdir(TASK_DIR))
    
    try:
        while True:
            time.sleep(5)
            current_files = set(os.listdir(TASK_DIR))
            
            # New files
            new_files = current_files - known_files
            for nf in new_files:
                if nf.endswith(".done"):
                    log(f"DETECTED: [TASK COMPLETED] -> {nf}")
                elif nf.endswith(".close"):
                    log(f"DETECTED: [TASK CLOSED] -> {nf}")
                elif nf.endswith(".todo"):
                    log(f"DETECTED: [NEW TASK] -> {nf}")
                else:
                    log(f"DETECTED: [NEW FILE] -> {nf}")
            
            # Removed files
            removed_files = known_files - current_files
            for rf in removed_files:
                log(f"DETECTED: [FILE REMOVED] -> {rf}")
            
            known_files = current_files
            
    except KeyboardInterrupt:
        log("Watcher stopped by user.")
    except Exception as e:
        logger.exception(f"Watcher Error: {str(e)}")

if __name__ == "__main__":
    monitor()
