"""Model backends. The gate only needs `generate(image, prompt) -> str`.

Real backends (HF local, vLLM server) are added once the gated Patram repo is reachable.
"""

from __future__ import annotations

import random
from typing import Any, Protocol


class Backend(Protocol):
    name: str

    def generate(self, image: Any, prompt: str) -> str: ...


class ScriptedBackend:
    """Returns canned replies in order, cycling. For unit tests."""

    name = "scripted"

    def __init__(self, replies: list[str]):
        self.replies = replies
        self.calls: list[str] = []

    def generate(self, image: Any, prompt: str) -> str:
        self.calls.append(prompt)
        return self.replies[(len(self.calls) - 1) % len(self.replies)]


class NoisyOracleBackend:
    """Stand-in for Patram in offline tests: knows the truth, corrupts it at a set rate.

    Errors are 'confident' (same wrong value across prompts) with probability `sticky`,
    otherwise random per prompt. Lets us test that the gate separates the two cases.
    """

    name = "noisy-oracle"

    def __init__(self, truth: dict[str, str], error_rate: float, sticky: float, seed: int = 0):
        self.truth, self.error_rate, self.sticky = truth, error_rate, sticky
        self.rng = random.Random(seed)
        self._sticky_wrong: dict[str, str] = {}

    def _corrupt(self, value: str) -> str:
        if not value:
            return value
        i = self.rng.randrange(len(value))
        repl = self.rng.choice("0123456789ABCDEF")
        return value[:i] + repl + value[i + 1 :]

    def read_field(self, field: str) -> str:
        value = self.truth[field]
        if self.rng.random() >= self.error_rate:
            return value
        if self.rng.random() < self.sticky:
            return self._sticky_wrong.setdefault(field, self._corrupt(value))
        return self._corrupt(value)

    def generate(self, image: Any, prompt: str) -> str:
        raise NotImplementedError("use read_field in tests")
