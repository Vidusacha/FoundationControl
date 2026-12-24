import os
import json
import logging
import re
from pathlib import Path
from typing import List, Dict, Any, Optional

class RunStatus:
    SUCCESS = "Success"
    GAME_NOT_FOUND = "Game not found"
    OCR_FAILED = "OCR failed"
    SHEETS_FAILED = "Sheets failed"
    OTHER_ERROR = "Other error"

class Monitor:
    def __init__(self, runs_dir: str = "data/runs", logs_dir: str = "data/logs"):
        self.runs_dir = Path(runs_dir)
        self.logs_dir = Path(logs_dir)
        self.logger = logging.getLogger("Monitor")

    def _get_run_files(self, run_id: str) -> Dict[str, Optional[Path]]:
        return {
            "manifest": self.runs_dir / run_id / "manifest.json",
            "log": self.logs_dir / f"run_{run_id}.log"
        }

    def analyze_run(self, run_id: str) -> str:
        files = self._get_run_files(run_id)
        
        # 1. Check Manifest
        manifest_status = "unknown"
        if files["manifest"].exists():
            try:
                with open(files["manifest"], 'r', encoding='utf-8') as f:
                    manifest = json.load(f)
                    manifest_status = manifest.get("status", "unknown")
            except Exception as e:
                self.logger.error(f"Failed to read manifest for {run_id}: {e}")
        
        # 2. Check Logs (Optimized to read in chunks to avoid large memory usage)
        log_content_summary = ""
        if files["log"].exists():
            try:
                with open(files["log"], 'r', encoding='utf-8', errors='ignore') as f:
                    # We only need to scan for specific patterns, so we don't need the whole file in memory.
                    # For efficiency, we'll read the file in chunks and check each chunk.
                    chunk_size = 65536  # 64KB
                    while True:
                        chunk = f.read(chunk_size)
                        if not chunk:
                            break
                        log_content_summary += chunk
                        # Keep the summary size manageable if we are just looking for patterns
                        if len(log_content_summary) > 1000000: # 1MB limit for summary
                            log_content_summary = log_content_summary[-500000:] 
            except Exception as e:
                self.logger.error(f"Failed to read log for {run_id}: {e}")
        
        log_content = log_content_summary # For compatibility with existing logic
        
        # 3. Pattern Matching
        patterns = {
            "SHEETS_FAILED": [r"403", r"404", r"google", r"sheets", r"api"],
            "OCR_FAILED": [r"OCR", r"Tesseract"],
            "GAME_NOT_FOUND": [r"IsWindow", r"failed", r"False", r"game", r"window"],
            "CONNECTION_ERROR": [r"ConnectionError", r"TimeoutError"]
        }
        
        for status, regex_list in patterns.items():
            # Check if any pattern matches
            match_found = False
            if status == "SHEETS_FAILED":
                if "403" in log_content or "404" in log_content:
                    if any(kw in log_content.lower() for kw in ["google", "sheets", "api"]):
                        match_found = True
            elif status == "OCR_FAILED":
                if "OCR" in log_content:
                    match_found = True
            elif status == "GAME_NOT_FOUND":
                if "IsWindow" in log_content and ("failed" in log_content.lower() or "False" in log_content):
                    match_found = True
            elif status == "CONNECTION_ERROR":
                if "ConnectionError" in log_content or "TimeoutError" in log_content:
                    match_found = True

            if match_found:
                # Map internal name to RunStatus
                if status == "SHEETS_FAILED": return RunStatus.SHEETS_FAILED
                if status == "OCR_FAILED": return RunStatus.OCR_FAILED
                if status == "GAME_NOT_FOUND": return RunStatus.GAME_NOT_FOUND
                if status == "CONNECTION_ERROR": return RunStatus.OTHER_ERROR

        if "PermissionError" in log_content:
            return RunStatus.OTHER_ERROR
        
        # If error is detected in manifest or logs, try to categorize it
        if manifest_status == "error" or "error" in log_content.lower():
            if "OCR" in log_content:
                return RunStatus.OCR_FAILED
            if "Sheets" in log_content:
                return RunStatus.SHEETS_FAILED
            if any(kw in log_content.lower() for kw in ["game", "window"]):
                return RunStatus.GAME_NOT_FOUND
            return RunStatus.OTHER_ERROR

        if manifest_status == "ok":
            return RunStatus.SUCCESS
            
        return RunStatus.OTHER_ERROR

    def detect_error_patterns(self, log_path: Path) -> Dict[str, int]:
        """Analyzes a log file for common error patterns."""
        if not log_path.exists():
            return {}
        
        patterns = {
            "403_forbidden": r"403",
            "404_not_found": r"404",
            "connection_error": r"ConnectionError|TimeoutError",
            "ocr_failure": r"TesseractError|OCR failed",
            "window_lost": r"IsWindow|Access is denied"
        }
        
        findings = {}
        try:
            content = log_path.read_text(encoding="utf-8", errors="ignore")
            for name, pattern in patterns.items():
                matches = len(re.findall(pattern, content, re.IGNORECASE))
                if matches > 0:
                    findings[name] = matches
        except Exception as e:
            self.logger.error(f"Failed to analyze patterns in {log_path}: {e}")
            
        return findings


    def generate_report(self, run_ids: List[str]) -> str:
        report = []
        report.append("Health Report")
        report.append("=" * 20)
        
        summary = {
            RunStatus.SUCCESS: 0,
            RunStatus.GAME_NOT_FOUND: 0,
            RunStatus.OCR_FAILED: 0,
            RunStatus.SHEETS_FAILED: 0,
            RunStatus.OTHER_ERROR: 0,
            "unknown": 0
        }

        details = []

        for run_id in sorted(run_ids):
            status = self.analyze_run(run_id)
            summary[status] = summary.get(status, 0) + 1
            details.append(f"{run_id}: {status}")

        report.append("\nSummary:")
        for status, count in summary.items():
            if count > 0:
                report.append(f"- {status}: {count}")

        report.append("\nDetails:")
        report.extend(details)

        return "\n".join(report)

    def run_health_check(self):
        if not self.runs_dir.exists():
            print(f"Error: Runs directory {self.runs_dir} does not exist.")
            return

        run_ids = [d.name for d in self.runs_dir.iterdir() if d.is_dir()]
        if not run_ids:
            print("No runs found.")
            return

        report = self.generate_report(run_ids)
        print(report)
        
        # Write to health_status.txt as requested
        with open("health_status.txt", "w", encoding="utf-8") as f:
            f.write(report)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    monitor = Monitor()
    monitor.run_health_check()
