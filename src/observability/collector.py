import sqlite3
import json
import re
from pathlib import Path
from typing import List, Dict, Any, Optional
from .metrics_schema import MetricEntry, MetricSchema

class MetricsCollector:
    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or Path("data/metrics.db")
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    metric_name TEXT NOT NULL,
                    value REAL NOT NULL,
                    timestamp REAL NOT NULL,
                    module TEXT,
                    run_id TEXT,
                    tags TEXT
                )
            """)
            conn.commit()

    def record_metric(self, entry: MetricEntry):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO metrics (metric_name, value, timestamp, module, run_id, tags) VALUES (?, ?, ?, ?, ?, ?)",
                (
                    entry.metric_name,
                    entry.value,
                    entry.timestamp,
                    entry.module,
                    entry.run_id,
                    json.dumps(entry.tags)
                )
            )
            conn.commit()

    def collect_from_logs(self, logs_dir: Path):
        """
        Scans log files for specific metric patterns.
        Example pattern: METRIC: <name>=<value> [module=<module>] [run_id=<run_id>]
        """
        if not logs_dir.exists():
            return

        # Pattern to match: METRIC: cpu_usage=45.2 [module=scanner] [run_id=run_123]
        metric_pattern = re.compile(r"METRIC:\s+(\w+)=([\d.]+)\s+\[module=(\w+)\](?:\s+\[run_id=([^\]]+)\])?")

        for log_file in logs_dir.glob("*.log"):
            try:
                with open(log_file, "r", encoding="utf-8") as f:
                    for line in f:
                        match = metric_pattern.search(line)
                        if match:
                            name, value, module, run_id = match.groups()
                            entry = MetricEntry(
                                metric_name=name,
                                value=float(value),
                                module=module,
                                run_id=run_id,
                                tags={"source": "log", "file": log_file.name}
                            )
                            self.record_metric(entry)
            except Exception as e:
                print(f"Error reading {log_file}: {e}")

    def get_latest_metrics(self, metric_name: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
        query = "SELECT metric_name, value, timestamp, module, run_id, tags FROM metrics"
        params = []
        if metric_name:
            query += " WHERE metric_name = ?"
            params.append(metric_name)
        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    def query_range(self, metric_name: str, start_time: float, end_time: float) -> List[Dict[str, Any]]:
        query = """
            SELECT metric_name, value, timestamp, module, run_id, tags 
            FROM metrics 
            WHERE metric_name = ? AND timestamp BETWEEN ? AND ?
            ORDER BY timestamp ASC
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(query, (metric_name, start_time, end_time))
            return [dict(row) for row in cursor.fetchall()]
