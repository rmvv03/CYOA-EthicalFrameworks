"""Loads scenario data and tracks the player's path through it."""
from dataclasses import dataclass, field
from pathlib import Path

import yaml

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def load_frameworks() -> dict:
    with open(DATA_DIR / "frameworks.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)["frameworks"]


def load_scenarios() -> list[dict]:
    scenarios = []
    for path in sorted((DATA_DIR / "scenarios").glob("*.yaml")):
        with open(path, encoding="utf-8") as f:
            scenarios.append(yaml.safe_load(f))
    return scenarios


@dataclass
class Step:
    node_id: str
    prompt: str
    choices: list[dict]
    picked: int


@dataclass
class GameState:
    scenario: dict
    framework: str
    current: str = ""
    history: list[Step] = field(default_factory=list)

    def __post_init__(self):
        self.current = self.current or self.scenario["start"]

    @property
    def node(self) -> dict:
        return self.scenario["nodes"][self.current]

    @property
    def finished(self) -> bool:
        return bool(self.node.get("ending"))

    def choose(self, index: int) -> None:
        choices = self.node["choices"]
        self.history.append(Step(self.current, self.node["text"], choices, index))
        self.current = choices[index]["next"]

    def scores(self) -> dict[str, int]:
        """Total points per framework across every choice made."""
        totals: dict[str, int] = {}
        for step in self.history:
            for fw, pts in step.choices[step.picked].get("scores", {}).items():
                totals[fw] = totals.get(fw, 0) + pts
        return totals

    def max_possible(self, framework: str) -> int:
        """Best score the player could have reached for a framework on their path's steps."""
        return sum(
            max(c.get("scores", {}).get(framework, 0) for c in step.choices)
            for step in self.history
        )
