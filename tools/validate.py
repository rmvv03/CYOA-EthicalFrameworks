"""Check every scenario for mistakes before you play it.

Usage: python tools/validate.py
Needs PyYAML (pip install pyyaml). Exits non-zero if anything is broken.
"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from game.engine import DATA_DIR, GameState, load_frameworks  # noqa: E402

import yaml  # noqa: E402


def check_choice(c: dict, where: str, fw_keys: set, stat_keys: set, nodes: dict | None) -> list[str]:
    errs = []
    for key in ("text", "outcome", "scores", "why"):
        if key not in c:
            errs.append(f"{where}: choice '{c.get('text', '?')}' is missing '{key}'")
    if nodes is not None:
        if "next" not in c:
            errs.append(f"{where}: choice '{c.get('text', '?')}' has no 'next'")
        elif c["next"] not in nodes:
            errs.append(f"{where}: 'next: {c['next']}' is not a node")
    for k in c.get("scores", {}):
        if k not in fw_keys:
            errs.append(f"{where}: unknown framework '{k}' in scores")
    missing = fw_keys - set(c.get("scores", {}))
    if missing:
        errs.append(f"{where}: no score for {sorted(missing)}")
    if set(c.get("why", {})) != fw_keys and "why" in c:
        errs.append(f"{where}: 'why' should have exactly {sorted(fw_keys)}")
    for k in c.get("effects") or {}:
        if k not in stat_keys:
            errs.append(f"{where}: unknown stat '{k}' in effects")
    return errs


def check(path: Path, fw_keys: set) -> list[str]:
    sc = yaml.safe_load(path.read_text(encoding="utf-8"))
    name = path.name
    errs = []
    for key in ("id", "title", "intro", "start", "nodes"):
        if key not in sc:
            errs.append(f"{name}: missing top-level '{key}'")
    if errs:
        return errs
    nodes, stats = sc["nodes"], sc.get("stats") or {}
    stat_keys = set(stats)
    if sc["start"] not in nodes:
        errs.append(f"{name}: start '{sc['start']}' is not a node")

    for key, d in stats.items():
        if d.get("fail") and d["fail"] not in nodes:
            errs.append(f"{name}: stat '{key}' fails to missing node '{d['fail']}'")
        elif d.get("fail") and not nodes[d["fail"]].get("ending"):
            errs.append(f"{name}: fail node '{d['fail']}' must be an ending")

    for nid, node in nodes.items():
        where = f"{name}:{nid}"
        if "text" not in node:
            errs.append(f"{where}: no text")
        if node.get("ending"):
            if node.get("choices"):
                errs.append(f"{where}: an ending can't have choices")
            continue
        if not node.get("choices"):
            errs.append(f"{where}: not an ending and has no choices")
        for c in node.get("choices", []):
            errs += check_choice(c, where, fw_keys, stat_keys, nodes)

    for ev in sc.get("events") or []:
        where = f"{name}:event:{ev.get('id', '?')}"
        for k in ev.get("effects") or {}:
            if k not in stat_keys:
                errs.append(f"{where}: unknown stat '{k}'")
        for b in ev.get("before") or []:
            if b not in nodes:
                errs.append(f"{where}: before '{b}' is not a node")
        for c in ev.get("choices") or []:
            errs += check_choice(c, where, fw_keys, stat_keys, None)

    # Reachability (fail nodes are reachable through stats)
    seen, todo = set(), [sc["start"]] + [d["fail"] for d in stats.values() if d.get("fail")]
    while todo:
        nid = todo.pop()
        if nid in seen or nid not in nodes:
            continue
        seen.add(nid)
        todo += [c["next"] for c in nodes[nid].get("choices", []) if "next" in c]
    for nid in set(nodes) - seen:
        errs.append(f"{name}: node '{nid}' can never be reached")
    return errs


def simulate(path: Path, frameworks: dict, runs: int = 2000) -> str:
    sc = yaml.safe_load(path.read_text(encoding="utf-8"))
    rng = random.Random(1)
    endings, lengths = {}, []
    for _ in range(runs):
        state = GameState(sc, rng.choice(list(frameworks)))
        guard = 0
        while not state.finished:
            state.choose(rng.randrange(len(state.node["choices"])))
            ev = state.roll_event(rng)
            if ev:
                state.resolve_event(ev, rng.randrange(len(ev["choices"])) if ev.get("choices") else None)
            guard += 1
            assert guard < 100, f"{path.name}: possible infinite loop"
        state.closest_framework(frameworks)
        endings[state.current] = endings.get(state.current, 0) + 1
        lengths.append(len(state.history))
    summary = ", ".join(f"{k} {v * 100 // runs}%" for k, v in sorted(endings.items(), key=lambda kv: -kv[1]))
    return f"  {min(lengths)}-{max(lengths)} steps | {summary}"


def main() -> int:
    frameworks = load_frameworks()
    fw_keys = set(frameworks)
    total = 0
    for path in sorted((DATA_DIR / "scenarios").glob("*.yaml")):
        errs = check(path, fw_keys)
        total += len(errs)
        print(("OK   " if not errs else "FAIL ") + path.name)
        for e in errs:
            print("     " + e)
        if not errs and not path.name.startswith("_"):
            print(simulate(path, frameworks))
    print(f"\n{total} problem(s) found.")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
