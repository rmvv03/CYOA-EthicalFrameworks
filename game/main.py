"""Terminal front end: Oregon-Trail-style choose-your-own-adventure."""
import random
import textwrap
import time

from rich.console import Console, Group
from rich.live import Live
from rich.markup import escape
from rich.panel import Panel
from rich.prompt import IntPrompt, Prompt
from rich.table import Table
from rich.text import Text

from game.engine import GameState, load_frameworks, load_scenarios
from game.wheel import spin

console = Console()

# Everyone who has played since the container started (shown on the title screen).
HALL_OF_ETHICS: list[dict] = []

# --------------------------------------------------------------------------- art
_GLYPHS = {
    "E": ["████", "█   ", "███ ", "█   ", "████"],
    "T": ["█████", "  █  ", "  █  ", "  █  ", "  █  "],
    "H": ["█  █", "█  █", "████", "█  █", "█  █"],
    "I": ["███", " █ ", " █ ", " █ ", "███"],
    "C": [" ███", "█   ", "█   ", "█   ", " ███"],
    "S": [" ███", "█   ", " ██ ", "   █", "███ "],
    "R": ["███ ", "█  █", "███ ", "█ █ ", "█  █"],
    "A": [" ██ ", "█  █", "████", "█  █", "█  █"],
    "L": ["█   ", "█   ", "█   ", "█   ", "████"],
    " ": ["  ", "  ", "  ", "  ", "  "],
}

WAGON = [
    "  _________        ",
    " (_________)   _/) ",
    "  |_______|===(oo) ",
    "   O     O    /  \\ ",
]

LANDSCAPE = r"""
          /\                 /\    /\
     /\  /  \      /\       /  \  /  \        /\
    /  \/    \    /  \  /\ /    \/    \  /\  /  \
___/          \__/    \/  \              \/  \/    \___"""

RANKS = [  # (minimum match with your assigned framework, title)
    (0.9, "Trail Guide of Integrity"),
    (0.7, "Seasoned Pioneer"),
    (0.45, "Weary Traveler"),
    (0.2, "Greenhorn"),
    (0.0, "Lost on the Trail"),
]


def banner(word: str) -> Text:
    rows = ["  ".join(_GLYPHS[ch][r] for ch in word) for r in range(5)]
    text = Text()
    for i, row in enumerate(rows):
        text.append(row + "\n", style=["bold green", "bold green", "bold yellow", "bold yellow", "bold red"][i])
    return text


# ---------------------------------------------------------------------- helpers
def pause(msg: str = "Press [bold]Enter[/] to continue") -> None:
    Prompt.ask(msg, default="", show_default=False)


def pick(prompt: str, options: list[str]) -> int:
    for i, opt in enumerate(options, 1):
        console.print(f"  [bold cyan]{i}.[/] {opt}")
    n = IntPrompt.ask(prompt, choices=[str(i) for i in range(1, len(options) + 1)], show_choices=False)
    return n - 1


def pick_shuffled(prompt: str, choices: list[dict]) -> int:
    """Show story choices in a random order so players can't learn which slot each framework favors.

    Returns the index in the original (file) order, which is what the engine and roadmap use.
    """
    order = random.sample(range(len(choices)), len(choices))
    return order[pick(prompt, [choices[i]["text"] for i in order])]


def fmt(points: int) -> str:
    return "0" if points == 0 else f"{points:+d}"


def gauge(value: int, top: int, width: int = 12) -> Text:
    filled = round(value / top * width) if top else 0
    color = "green" if value > top * 0.6 else "yellow" if value > top * 0.3 else "red"
    return Text.assemble(("█" * filled, color), ("░" * (width - filled), "grey37"), (f" {value:>3}", "bold " + color))


def status_bar(state: GameState, frameworks: dict) -> Panel | None:
    if not state.stat_defs:
        return None
    grid = Table.grid(padding=(0, 3))
    for _ in state.stat_defs:
        grid.add_column()
    grid.add_row(*[Text(d["name"], style="bold") for d in state.stat_defs.values()])
    grid.add_row(*[gauge(state.stats[k], d.get("max", 100)) for k, d in state.stat_defs.items()])
    decisions = sum(1 for s in state.history if not s.event)
    return Panel(
        grid,
        title=f"[bold]{state.node.get('when', '')}[/]",
        subtitle=f"[dim]{frameworks[state.framework]['name']} · decision {decisions + 1}[/]",
        border_style="grey50",
        expand=False,
    )


def show_changes(state: GameState, changes: dict[str, int]) -> None:
    parts = []
    for key, delta in changes.items():
        if delta:
            arrow, color = ("▲", "green") if delta > 0 else ("▼", "red")
            parts.append(f"[{color}]{state.stat_defs[key]['name']} {arrow} {abs(delta)}[/]")
    if parts:
        console.print("   " + "   ".join(parts))


def travel(state: GameState) -> None:
    """Wagon rolls across the screen between stops."""
    if not console.is_terminal:
        return
    width = max(10, min(console.width - len(WAGON[0]) - 4, 56))
    with Live(console=console, transient=True, refresh_per_second=40) as live:
        for x in range(0, width, 2):
            art = "\n".join(" " * x + line for line in WAGON)
            ground = "‾" * (width + len(WAGON[0]))
            live.update(Text(f"{art}\n{ground}", style="yellow"))
            time.sleep(0.02)


def tombstone(name: str, epitaph: str) -> Text:
    inner = 27
    lines = ["", "HERE LIES", "", name[:inner - 2], ""] + textwrap.wrap(epitaph, inner - 4) + [""]
    art = ["      " + "_" * (inner - 2), "     /" + " " * (inner - 2) + "\\"]
    art += ["    |" + line.center(inner - 1) + "|" for line in lines]
    art += ["    |" + "_" * (inner - 1) + "|", "  \\\\|//   \\\\|//  \\\\|//  \\\\|//"]
    return Text("\n".join(art), style="grey82")


def rank_for(match: float) -> str:
    return next(title for floor, title in RANKS if match >= floor)


# ----------------------------------------------------------------------- screens
def title_screen() -> None:
    console.clear()
    console.print(Panel(
        Group(banner("ETHICS"), banner("TRAIL"), Text(LANDSCAPE, style="green"),
              Text("\n" + "\n".join(WAGON), style="yellow")),
        subtitle="[bold]An ethical choose-your-own-adventure[/]", border_style="green", expand=False,
    ))
    if HALL_OF_ETHICS:
        console.print(hall_table(limit=5))


def hall_table(limit: int | None = None) -> Table:
    rows = sorted(HALL_OF_ETHICS, key=lambda r: r["match"], reverse=True)[:limit]
    table = Table(title="[bold yellow]Hall of Ethics[/]", header_style="bold")
    for col in ("Traveler", "Scenario", "Framework", "Score", "Rank", "Fate"):
        table.add_column(col)
    for r in rows:
        table.add_row(escape(r["name"]), r["scenario"], r["framework"], r["score"], r["rank"], r["fate"])
    return table


def learn_frameworks(frameworks: dict) -> None:
    console.clear()
    console.rule("[bold]The Three Ethical Frameworks")
    for fw in frameworks.values():
        body = (
            f"[italic]{fw['summary']}[/]\n\n"
            f"[bold]Asks:[/] {fw.get('question', '')}\n"
            f"[bold]Thinkers:[/] {fw.get('thinkers', '')}\n"
            f"[green]Strength:[/] {fw.get('strength', '')}\n"
            f"[red]Weakness:[/] {fw.get('weakness', '')}"
        )
        console.print(Panel(body, title=f"[bold]{fw['name']}[/]", border_style="cyan"))
    console.print(
        "In every scenario, each choice earns points under all three frameworks. "
        "The wheel decides which one [bold]you[/] are judged by. Try to act the way your framework would."
    )
    pause("Press [bold]Enter[/] to return")


def choose_scenario(scenarios: list[dict]) -> dict:
    console.rule("[bold]Choose Your Trail")
    labels = []
    for s in scenarios:
        tag = "[cyan]\\[Cyber][/]" if s.get("cyber") else "[magenta]\\[Everyday][/]"
        labels.append(f"{tag} [bold]{s['title']}[/]\n       [dim]{s.get('blurb', '')}[/]")
    labels.append("[yellow]\\[?][/] [bold]Let fate choose[/]")
    idx = pick("Which trail?", labels)
    return random.choice(scenarios) if idx == len(scenarios) else scenarios[idx]


def choose_framework(frameworks: dict) -> str:
    console.print(Panel("Fate decides which ethical framework you must live by.", title="Your Ethics"))
    pause("Press [bold]Enter[/] to spin the wheel")
    key = spin(console, frameworks)
    fw = frameworks[key]
    console.print(Panel(
        f"[bold]{fw['name']}[/]\n{fw['summary']}\n\n[dim]Before every choice, ask:[/] [italic]{fw.get('question', '')}[/]",
        title="The wheel has spoken", border_style="green",
    ))
    pause("Press [bold]Enter[/] to begin")
    return key


# -------------------------------------------------------------------------- game
def play(state: GameState, frameworks: dict, name: str) -> None:
    sc = state.scenario
    console.clear()
    console.print(Panel(sc["intro"].strip(), title=f"[bold]{sc['title']}[/]", border_style="green"))
    if state.stat_defs:
        console.print(
            "[dim]Keep an eye on your supplies. If any of these runs out, your journey ends early:[/] "
            + ", ".join(f"[bold]{d['name']}[/]" for d in state.stat_defs.values())
        )
    pause("Press [bold]Enter[/] to set out")

    while not state.finished:
        console.print()
        bar = status_bar(state, frameworks)
        if bar:
            console.print(bar)
        console.print(Panel(state.node["text"].strip(), border_style="white"))
        idx = pick_shuffled("What do you do?", state.node["choices"])
        show_changes(state, state.choose(idx))

        event = state.roll_event()
        if event:
            console.print()
            console.print(Panel(
                event["text"].strip(),
                title=f"[bold red]⚠ RANDOM EVENT: {event.get('title', 'Something Unexpected')}[/]",
                subtitle="[dim]Unexpected events can happen at random between stops[/]",
                border_style="red",
            ))
            if event.get("choices"):
                e_idx = pick_shuffled("What do you do?", event["choices"])
                show_changes(state, state.resolve_event(event, e_idx))
            else:
                show_changes(state, state.resolve_event(event))
                pause()

        if not state.finished:
            travel(state)

    console.print()
    node = state.node
    if state.failed:
        stat = state.stat_defs[state.failed]["name"]
        console.print(Panel(
            Group(Text(node["text"].strip() + "\n"), tombstone(name, node.get("epitaph", f"Ran out of {stat}."))),
            title=f"[bold red]{node.get('title', 'Your journey has ended')}[/]", border_style="red",
        ))
    else:
        console.print(Panel(node["text"].strip(), title=f"[bold magenta]{node.get('title', 'The End')}[/]",
                            border_style="magenta"))
    pause("Press [bold]Enter[/] to see your roadmap")


def show_roadmap(state: GameState, frameworks: dict, name: str) -> dict:
    console.rule("[bold]Your Roadmap: what happened, and what could have")
    for n, step in enumerate(state.history, 1):
        label = "[red]Random Event[/]" if step.event else (step.when or "")
        console.print(f"\n[bold]Step {n}[/]  [dim]{label}[/]")
        console.print(Text(" ".join(step.prompt.split()), style="italic"))
        for i, c in enumerate(step.choices):
            scores, why = c.get("scores", {}), c.get("why", {})
            if i == step.picked:
                console.print(f"  [bold green]▶ YOU: {c['text']}[/]")
                console.print(f"     [green]→ {c.get('outcome', '')}[/]")
                for key, fw in frameworks.items():
                    style = "bold yellow" if key == state.framework else "white"
                    console.print(
                        f"       [{style}]{fw['name']:<15} {fmt(scores.get(key, 0)):>3}[/]  [dim]{why.get(key, '')}[/]"
                    )
            else:
                compact = " · ".join(f"{fw.get('short', fw['name'][0])} {fmt(scores.get(k, 0))}"
                                     for k, fw in frameworks.items())
                console.print(f"  [dim]  instead: {c['text']}[/]")
                console.print(f"     [dim]→ {c.get('outcome', '')}   [{compact}][/]")

    scores = state.scores()
    table = Table(title="\nFramework Scores", header_style="bold")
    table.add_column("Framework")
    table.add_column("Your score", justify="right")
    table.add_column("Best possible", justify="right")
    table.add_column("Match", justify="right")
    for key, fw in frameworks.items():
        style = "bold yellow" if key == state.framework else ""
        label = fw["name"] + ("  ◀ your framework" if key == state.framework else "")
        table.add_row(label, str(scores.get(key, 0)), str(state.max_possible(key)),
                      f"{state.match(key):.0%}", style=style)
    console.print(table)

    mine, best = scores.get(state.framework, 0), state.max_possible(state.framework)
    match = state.match(state.framework)
    rank = rank_for(match)
    closest = state.closest_framework(frameworks)
    assigned_name = frameworks[state.framework]["name"]
    console.print(
        f"\nThe wheel made you a follower of [bold]{assigned_name}[/]. "
        f"You scored [bold]{mine}[/] of a possible [bold]{best}[/] on your path."
    )
    if closest == state.framework:
        console.print(f"Your choices fit [bold]{assigned_name}[/] better than any other framework. Well traveled.")
    else:
        console.print(
            f"But your choices looked most like [bold]{frameworks[closest]['name']}[/]. "
            f"[dim]{frameworks[closest].get('question', '')}[/]"
        )
    console.print(Panel(f"[bold]{rank}[/]", title="Your Rank", border_style="yellow", expand=False))

    node = state.node
    fate = f"Died: {state.stat_defs[state.failed]['name']}" if state.failed else node.get("title", "Finished")
    return {
        "name": name, "scenario": state.scenario["title"], "framework": assigned_name,
        "score": f"{mine}/{best}", "match": match, "rank": rank, "fate": fate,
    }


def new_journey(frameworks: dict, scenarios: list[dict]) -> None:
    console.clear()
    name = Prompt.ask("What is your name, traveler?", default="Traveler").strip() or "Traveler"
    name = name[:24]
    scenario = choose_scenario(scenarios)
    state = GameState(scenario, choose_framework(frameworks))
    play(state, frameworks, name)
    HALL_OF_ETHICS.append(show_roadmap(state, frameworks, name))
    pause("Press [bold]Enter[/] to return to the trail head")


def main() -> None:
    frameworks = load_frameworks()
    scenarios = load_scenarios()
    while True:
        title_screen()
        choice = pick("Your choice", [
            "Travel the trail",
            "Learn about the ethical frameworks",
            "See the Hall of Ethics",
            "Quit",
        ])
        if choice == 0:
            try:
                new_journey(frameworks, scenarios)
            except KeyboardInterrupt:  # Ctrl-C mid-game goes back to the title, not out of the program
                console.print("\n[dim]Journey abandoned.[/]")
                time.sleep(0.8)
        elif choice == 1:
            learn_frameworks(frameworks)
        elif choice == 2:
            console.clear()
            console.print(hall_table() if HALL_OF_ETHICS else "[dim]No one has finished the trail yet.[/]")
            pause("Press [bold]Enter[/] to return")
        else:
            console.print("[dim]Safe travels.[/]")
            return
