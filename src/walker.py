"""Walker — движение между узлами графа состояний.

Walker не выполняет реальных кликов сам по себе: он выбирает следующий
действие на основе GraphManager и передаёт его в InteractionEngine.
По умолчанию InteractionEngine — NullInteractionEngine, поэтому без явного
запроса на реальное взаимодействие ничего не нажимается.
"""
from __future__ import annotations

import random
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from .interaction import InteractionEngine, NullInteractionEngine


@dataclass(frozen=True)
class WalkerTarget:
    """Цель одного шага обхода: элемент и целевой экран."""

    element_id: Optional[str]
    target_screen_id: str
    transition_id: Optional[str]
    action_type: Optional[str]


class SafetyStop:
    """Kill-switch: стоповый файл (по умолчанию .walker_stop)."""

    def __init__(self, path: Optional[str | Path] = None):
        self.path = Path(path) if path is not None else Path(".walker_stop")

    def check(self) -> bool:
        return self.path.exists()

    def request(self) -> None:
        self.path.write_text("", encoding="utf-8")


class Walker:
    """Навигатор по GraphManager с поддержкой policy и dry-run взаимодействия."""

    def __init__(
        self,
        graph: Any,
        scanner: Any,
        interaction: Optional[InteractionEngine] = None,
        stop: Optional[SafetyStop] = None,
        manifest: Optional[dict[str, Any]] = None,
        config: Optional[dict[str, Any]] = None,
    ):
        self.graph = graph
        self.scanner = scanner
        self.interaction = interaction if interaction is not None else NullInteractionEngine()
        self.stop = stop if stop is not None else SafetyStop()
        self.manifest = manifest
        self.config = config
        self.visited: set[str] = set()
        self._throttle_factor = 1.0

    def set_throttle(self, factor: float):
        """Adjust the walker's speed. Factor > 1.0 increases delay between steps."""
        self._throttle_factor = factor
    def get_next_action(self, current_screen_id: str, policy: str = "random") -> Optional[WalkerTarget]:
        transitions = self.graph.get_transitions(from_screen_id=current_screen_id)
        if not transitions:
            return None

        # Валидные переходы: целевой экран должен существовать.
        valid: list[dict[str, Any]] = []
        for transition in transitions:
            target_id = transition.get("to_screen_id")
            if target_id is None:
                continue
            if self.graph.get_screen(target_id) is None:
                continue
            valid.append(transition)

        if not valid:
            return None

        if policy == "random":
            transition = random.choice(valid)
        elif policy == "shortest_path":
            transition = self._shortest_path_transition(current_screen_id, valid)
        elif policy == "explore_new":
            self.visited.add(current_screen_id)
            transition = self._explore_new_transition(current_screen_id, valid)
        else:
            raise ValueError(f"unknown policy: {policy}")

        return WalkerTarget(
            element_id=transition.get("element_id"),
            target_screen_id=transition["to_screen_id"],
            transition_id=transition.get("id"),
            action_type=transition.get("action_type"),
        )

    def _shortest_path_transition(self, current_screen_id: str, transitions: list[dict[str, Any]]) -> dict[str, Any]:
        """Простейший вариант: переход к экрану без исходящих переходов."""
        for transition in transitions:
            target_id = transition["to_screen_id"]
            if not self.graph.get_transitions(from_screen_id=target_id):
                return transition
        return random.choice(transitions)

    def _explore_new_transition(self, current_screen_id: str, transitions: list[dict[str, Any]]) -> dict[str, Any]:
        for transition in transitions:
            target_id = transition["to_screen_id"]
            if target_id not in self.visited:
                return transition
        # Если все целевые экраны уже посещены, выбираем случайный.
        return random.choice(transitions)

    # -------------------------------------------------------------- выполнение
    def execute_action(self, element_id: Optional[str], window_info: Any, manifest: Optional[dict[str, Any]] = None, config: Optional[dict[str, Any]] = None) -> dict[str, Any]:
        if element_id is None:
            return {"executed": False, "reason": "no element_id"}
        element = None
        if self.graph is not None:
            element = self.graph.get_element(element_id)
        return self.interaction.execute(element_id, window_info, element=element, manifest=manifest, config=config)

    # ------------------------------------------------------------------ цикл
    def run_exploration_loop(
        self,
        window_info: Any,
        duration_seconds: float = 10.0,
        wait_seconds: float = 0.5,
        max_iterations: Optional[int] = None,
        policy: str = "random",
        manifest: Optional[dict[str, Any]] = None,
        config: Optional[dict[str, Any]] = None,
    ) -> list[dict[str, Any]]:
        """Пока не истечёт время/ограничение или не сработает SafetyStop.
        
        Возвращает список результатов каждого шага: target + execution.
        """
        effective_manifest = manifest if manifest is not None else self.manifest
        effective_config = config if config is not None else self.config
        results: list[dict[str, Any]] = []
        start = time.monotonic()
        iteration = 0

        while not self.stop.check():
            if time.monotonic() - start >= duration_seconds:
                break
            if max_iterations is not None and iteration >= max_iterations:
                break

            scan = self.scanner.scan_screen(window_info)
            graph_info = scan.get("graph") if isinstance(scan, dict) else None
            if not graph_info or "screen_id" not in graph_info:
                break

            current_screen_id = graph_info["screen_id"]
            if current_screen_id is None:
                break
            target = self.get_next_action(current_screen_id, policy=policy)
            if target is None:
                break

            execution = self.execute_action(target.element_id, window_info, manifest=effective_manifest, config=effective_config)
            results.append(
                {
                    "target": target,
                    "execution": execution,
                }
            )
            iteration += 1
            time.sleep(wait_seconds * self._throttle_factor)

        return results
