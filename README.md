# Ethics Trail (CYBER 231 Final Project)

An old-school, Oregon-Trail-style choose-your-own-adventure that promotes ethical
behavior. A wheel assigns the player an ethical framework, they pick a trail
(scenario), and they try to make it to the end without running out of supplies.
At the end they get a roadmap showing what happened, what would have happened
with other choices, why each choice scored the way it did under every framework,
and a rank.

## Run it

Needs Docker Desktop.

```
docker compose build
docker compose run --rm game
```

Use `run` (not `up`) so you can type your choices. The `data/` folder is mounted
into the container, so scenario edits show up without rebuilding. Rebuild after
changing Python code: `docker compose build`.

The game loops back to the title screen after every run, so at the class demo
one person can play after another. Ctrl-C during a game abandons it and returns
to the title; "Quit" on the title screen exits. The Hall of Ethics keeps scores
until the container stops.

## How a game works

1. **Title screen**: travel the trail, learn about the three frameworks, see the
   Hall of Ethics, or quit.
2. **Pick a trail**, or let fate choose. Each scenario is tagged `[Cyber]` or
   `[Everyday]`.
3. **Spin the Wheel of Ethics** to be assigned Utilitarianism, Deontology or
   Virtue Ethics.
4. **Travel.** Each stop shows a status bar of three gauges (like food and
   health in Oregon Trail). Choices raise or lower them. Random trail events can
   pop up between stops, some with their own choices. If any gauge hits zero,
   the journey ends early with a tombstone.
5. **Roadmap.** Every step, the choice you made, what it led to, and the points
   it earned under each framework with a one-line reason. The other choices are
   shown with their outcomes and scores. Then a score table, which framework you
   actually acted most like, and your rank.

## Scenarios

| File | Title | Type |
|------|-------|------|
| `count_every_vote.yaml` | Count Every Vote: an election IT worker finds a hack that helps her own candidate | Cyber |
| `organ_trail.yaml` | The Organ Trail: a transplant coordinator with one liver and a lot of pressure | Everyday |
| `long_road_west.yaml` | The Long Road West: captain of a wagon company to Oregon in 1848 | Everyday |
| `finals_week.yaml` | Finals Week: a leaked answer key, a slacking teammate, a grading error | Everyday |
| `blackout_grid.yaml` | Blackout: The Grid Intrusion: a power utility analyst during a cyberattack | Cyber |
| `shelf_life.yaml` | Shelf Life: a food plant shift lead whose boss wants a safety log changed | Everyday |

## Project layout

```
game/engine.py             Game logic: stats, events, scoring
game/main.py               Terminal UI: title screen, status bar, roadmap
game/wheel.py              The framework wheel
data/frameworks.yaml       The three frameworks (with key question, strengths, weaknesses)
data/scenarios/*.yaml      One file per scenario (_template.yaml is skipped)
tools/validate.py          Checks every scenario for broken links and missing fields
tools/make_ascii.py        Makes the ASCII portrait for the wheel's reminder box
```

## Writing a scenario

Copy `data/scenarios/_template.yaml` to a new name (no leading `_`) and edit it.
The template explains every field. The short version:

- `stats`: three gauges, each with a `start` value and a `fail` node to jump to
  when it hits 0.
- `nodes`: each decision node has `when`, `text` and `choices`. Nodes with
  `ending: true` end the game (fail endings also get an `epitaph`).
- Each choice has `text`, `next`, `outcome` (shown on the roadmap), `scores`
  (points per framework), `why` (one reason per framework) and optional
  `effects` on the gauges.
- `events`: random events with a `chance`, and either `effects` or `choices`.

Then check it:

```
python tools/validate.py
```

It reports broken `next` links, missing scores or reasons, unreachable nodes,
and plays each scenario 2,000 times at random to show how often each ending
happens.

The ASCII portrait in the wheel's reminder box is stored as text in
`data/art/reminder_portrait.txt` (the source photo is not kept in the repo). To make
it from an image, run
`python tools/make_ascii.py <image> data/art/reminder_portrait.txt 24`
(needs `pip install pillow` locally; the container does not need it).
