from typing import List, Dict, Any, Optional
import statistics

class AnomalyDetector:
    def __init__(self, threshold_z_score: float = 3.0):
        self.threshold_z_score = threshold_z_score

    def detect_z_score_anomaly(self, values: List[float]) -> List[int]:
        """
        Detects anomalies using Z-score. 
        Returns indices of anomalous values.
        """
        if len(values) < 2:
            return []

        mean = statistics.mean(values)
        stdev = statistics.stdev(values)

        if stdev == 0:
            return []

        anomalies = []
        for i, val in enumerate(values):
            z_score = abs(val - mean) / stdev
            if z_score > self.threshold_z_score:
                anomalies.append(i)
        return anomalies

    def detect_drop_anomaly(self, values: List[float], min_drop_percent: float = 0.5) -> bool:
        """
        Detects if there is a significant drop in the last value compared to the mean.
        """
        if len(values) < 5:
            return False

        recent_val = values[-1]
        historical_mean = statistics.mean(values[:-1])

        if historical_mean == 0:
            return False

        drop_percent = (historical_mean - recent_val) / historical_mean
        return drop_percent >= min_drop_percent
