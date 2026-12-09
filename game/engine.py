"""Loads scenario data and tracks the player's path through it."""
import random
from dataclasses import dataclass, field
from pathlib import Path

import yaml

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def load_frameworks() -> dict:
    with open(DATA_DIR / "frameworks.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)["frameworks"]


def load_scenarios() -> list[dict]:
    """Every .yaml in data/scenarios/, sorted by its `order` field then file name.

    Files whose name starts with "_" (e.g. a template) are skipped.
    """
    scenarios = []
    for path in sorted((DATA_DIR / "scenarios").glob("*.yaml")):
        if path.name.startswith("_"):
            continue
        with open(path, encoding="utf-8") as f:
            scenarios.append(yaml.safe_load(f))
    return sorted(scenarios, key=lambda s: s.get("order", 99))


@dataclass
class Step:
    node_id: str
    prompt: str
    choices: list[dict]
    picked: int
    when: str = ""
    event: bool = False

    @property
    def choice(self) -> dict:
        return self.choices[self.picked]


@dataclass
class GameState:
    scenario: dict
    framework: str
    current: str = ""
    history: list[Step] = field(default_factory=list)
    stats: dict[str, int] = field(default_factory=dict)
    fired: set[str] = field(default_factory=set)
    failed: str | None = None  # key of the stat that ran out, if any

    def __post_init__(self):
        self.current = self.current or self.scenario["start"]
        if not self.stats:
            self.stats = {k: d.get("start", 50) for k, d in self.stat_defs.items()}

    # ---- reading the current position -------------------------------------
    @property
    def stat_defs(self) -> dict:
        return self.scenario.get("stats") or {}

    @property
    def node(self) -> dict:
        return self.scenario["nodes"][self.current]

    @property
    def finished(self) -> bool:
        return bool(self.node.get("ending"))

    # ---- making choices ----------------------------------------------------
    def choose(self, index: int) -> dict[str, int]:
        """Pick a choice at the current node. Returns how much each stat changed."""
        node = self.node
        choice = node["choices"][index]
        self.history.append(Step(self.current, node["text"], node["choices"], index, node.get("when", "")))
        changes = self._apply(choice.get("effects") or {})
        self.current = choice["next"]
        self._check_fail()
        return changes

    def roll_event(self, rng: random.Random | None = None) -> dict | None:
        """Maybe trigger a random trail event before the next node. Each event fires at most once."""
        if self.finished:
            return None
        rng = rng or random
        events = list(self.scenario.get("events") or [])
        rng.shuffle(events)
        for ev in events:
            if ev["id"] in self.fired:
                continue
            if ev.get("before") and self.current not in ev["before"]:
                continue
            if rng.random() < ev.get("chance", 0.3):
                self.fired.add(ev["id"])
                return ev
        return None

    def resolve_event(self, event: dict, index: int | None = None) -> dict[str, int]:
        """Apply an event's effects (and the player's choice, if the event has choices)."""
        effects = dict(event.get("effects") or {})
        if event.get("choices"):
            choice = event["choices"][index or 0]
            self.history.append(
                Step(f"event:{event['id']}", event["text"], event["choices"], index or 0,
                     event.get("title", "Trail Event"), event=True)
            )
            for k, v in (choice.get("effects") or {}).items():
                effects[k] = effects.get(k, 0) + v
        changes = self._apply(effects)
        self._check_fail()
        return changes

    def _apply(self, effects: dict) -> dict[str, int]:
        changes = {}
        for key, delta in effects.items():
            top = self.stat_defs[key].get("max", 100)
            old = self.stats[key]
            self.stats[key] = max(0, min(top, old + delta))
            changes[key] = self.stats[key] - old
        return changes

    def _check_fail(self) -> None:
        """If any gauge hits zero, the journey ends at that gauge's fail node (Oregon Trail style)."""
        if self.failed:
            return
        for key, value in self.stats.items():
            fail_node = self.stat_defs[key].get("fail")
            if value <= 0 and fail_node:
                self.failed = key
                self.current = fail_node
                return

    # ---- scoring -----------------------------------------------------------
    def scores(self) -> dict[str, int]:
        """Total points per framework across every choice made."""
        totals: dict[str, int] = {}
        for step in self.history:
            for fw, pts in step.choice.get("scores", {}).items():
                totals[fw] = totals.get(fw, 0) + pts
        return totals

    def max_possible(self, framework: str) -> int:
        """Best score the player could have reached for a framework on their path's steps."""
        return sum(max(c.get("scores", {}).get(framework, 0) for c in step.choices) for step in self.history)

    def min_possible(self, framework: str) -> int:
        return sum(min(c.get("scores", {}).get(framework, 0) for c in step.choices) for step in self.history)

    def match(self, framework: str) -> float:
        """0.0-1.0: where the player's score sits between the worst and best possible on their path."""
        lo, hi = self.min_possible(framework), self.max_possible(framework)
        if hi == lo:
            return 1.0
        return (self.scores().get(framework, 0) - lo) / (hi - lo)

    def closest_framework(self, frameworks: dict) -> str:
        """The framework the player's choices fit best (ties go to the assigned one)."""
        return max(frameworks, key=lambda k: (round(self.match(k), 3), k == self.framework))
