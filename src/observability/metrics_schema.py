from dataclasses import dataclass, asdict, field
from typing import Dict, Any, Optional
import time

@dataclass
class MetricEntry:
    metric_name: str
    value: float
    timestamp: float = field(default_factory=time.time)
    tags: Dict[str, str] = field(default_factory=dict)
    module: str = "unknown"
    run_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

@dataclass
class MetricSchema:
    """Defines the standard for metric storage."""
    STORAGE_TYPE: str = "sqlite"  # Or "json"
    DB_NAME: str = "metrics.db"
    LOG_FILE: str = "metrics.log"
