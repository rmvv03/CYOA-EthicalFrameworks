# Ethics Trail (CYBER 231 Final Project)

An old-school, Oregon-Trail-style choose-your-own-adventure that promotes ethical
behavior in cybersecurity. The player picks an ethical framework, works through a
scenario, and gets a roadmap at the end showing what happened, what would have
happened with other choices, and a score for each framework.

## Run it

Needs Docker Desktop.

```
docker compose run --rm game
```

Use `run` (not `up`) so you can type your choices. The `data/` folder is mounted
into the container, so scenario edits show up without rebuilding. Rebuild after
changing Python code: `docker compose build`.

## Project layout

```
game/              Python code (engine.py = logic, main.py = terminal UI)
data/frameworks.yaml       The ethical frameworks the player can pick
data/scenarios/*.yaml      One file per scenario (sample_grid.yaml is a placeholder)
```

## Writing a scenario

Copy `data/scenarios/sample_grid.yaml` and edit it. Each node has `text` and a list
of `choices`. Each choice has:

- `text`: what the player sees
- `next`: the id of the node it leads to
- `outcome`: one line shown on the end-of-game roadmap
- `scores`: points per framework (keys from `frameworks.yaml`)

At the start the player spins a wheel that randomly assigns one of the three
frameworks (`game/wheel.py`). The ASCII portrait in the reminder box is stored as text in
`data/art/reminder_portrait.txt` (the source photo is not kept in the repo). To make
it from an image, run
`python tools/make_ascii.py <image> data/art/reminder_portrait.txt 24`
(needs `pip install pillow` locally; the container does not need it).

Nodes with `ending: true` end the game. Every `.yaml` file in `data/scenarios/`
shows up in the scenario menu.
