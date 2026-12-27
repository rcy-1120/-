"""Deterministic step-navigation state, independent from Tkinter."""

from __future__ import annotations


class StepState:
    """Track the current zero-based step within a fixed list of steps."""

    def __init__(self, total_steps: int):
        if (
            isinstance(total_steps, bool)
            or not isinstance(total_steps, int)
            or total_steps < 1
        ):
            raise ValueError("total_steps 必须是正整数。")
        self._total_steps = total_steps
        self._index = 0

    @property
    def total_steps(self) -> int:
        return self._total_steps

    @property
    def index(self) -> int:
        return self._index

    @property
    def current_step_number(self) -> int:
        return self._index + 1

    @property
    def is_first(self) -> bool:
        return self._index == 0

    @property
    def is_last(self) -> bool:
        return self._index == self._total_steps - 1

    @property
    def progress(self) -> float:
        return self.current_step_number / self._total_steps

    @property
    def progress_text(self) -> str:
        return f"第 {self.current_step_number} / {self._total_steps} 步"

    def go_to(self, index: int) -> None:
        if (
            isinstance(index, bool)
            or not isinstance(index, int)
            or not (0 <= index < self._total_steps)
        ):
            raise ValueError("步骤索引超出范围。")
        self._index = index

    def next(self) -> bool:
        if self.is_last:
            return False
        self._index += 1
        return True

    def previous(self) -> bool:
        if self.is_first:
            return False
        self._index -= 1
        return True

    def reset(self) -> None:
        self._index = 0
