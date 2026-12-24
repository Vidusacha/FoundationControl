from typing import Any, Callable, Dict, List, Optional, Type
from pathlib import Path
import json
import logging

logger = logging.getLogger(__name__)

class ActionRegistry:
    def __init__(self):
        self._actions: Dict[str, Callable[..., Any]] = {}

    def register(self, name: str, func: Callable[..., Any]):
        """Registers a function with a name."""
        self._actions[name] = func
        logger.debug(f"Registered recovery action: {name}")

    def get(self, name: str) -> Optional[Callable[..., Any]]:
        """Retrieves a function by name."""
        return self._actions.get(name)

class SuggestionLoader:
    @staticmethod
    def load(path: Path) -> List[Dict[str, Any]]:
        """Loads suggestions from a JSON file."""
        if not path.exists():
            return []
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            logger.error(f"Failed to load suggestions from {path}: {e}")
            return []

    @staticmethod
    def save(path: Path, suggestions: List[Dict[str, Any]]):
        """Saves suggestions to a JSON file."""
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(suggestions, f, indent=4)
        except IOError as e:
            logger.error(f"Failed to save suggestions to {path}: {e}")
