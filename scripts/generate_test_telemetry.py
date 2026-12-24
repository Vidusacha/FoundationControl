import json
import time
from pathlib import Path

def generate_telemetry(file_path: Path):
    file_path.parent.mkdir(parents=True, exist_ok=True)
    
    events = [
        # Pattern 1: WindowLostError happens after a certain action
        {"event_type": "error", "timestamp": time.time() - 100, "run_id": "1", "data": {"error_type": "WindowLostError", "context": {"last_action": "click_button", "window_title": "App1"}}},
        {"event_type": "error", "timestamp": time.time() - 90, "run_id": "1", "data": {"error_type": "WindowLostError", "context": {"last_action": "click_button", "window_title": "App1"}}},
        {"event_type": "error", "timestamp": time.time() - 80, "run_id": "1", "data": {"error_type": "WindowLostError", "context": {"last_action": "click_button", "window_title": "App1"}}},
        
        # Pattern 2: TransientOCRFailureError
        {"event_type": "error", "timestamp": time.time() - 70, "run_id": "2", "data": {"error_type": "TransientOCRFailureError", "context": {"screen_id": "main"}}},
        {"event_type": "error", "timestamp": time.time() - 60, "run_id": "2", "data": {"error_type": "TransientOCRFailureError", "context": {"screen_id": "main"}}},
        
        # Random noise
        {"event_type": "info", "timestamp": time.time() - 50, "run_id": "3", "data": {"message": "System started"}},
        {"event_type": "error", "timestamp": time.time() - 40, "run_id": "4", "data": {"error_type": "ProcessUnresponsiveError", "context": {"pid": 1234}}},
    ]
    
    with open(file_path, "w", encoding="utf-8") as f:
        for event in events:
            f.write(json.dumps(event) + "\n")

if __name__ == "__main__":
    generate_telemetry(Path("data/telemetry.jsonl"))
