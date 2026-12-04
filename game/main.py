"""Terminal front end: Oregon-Trail-style choose-your-own-adventure."""
from rich.console import Console
from rich.panel import Panel
from rich.prompt import IntPrompt, Prompt
from rich.table import Table

from game.engine import GameState, load_frameworks, load_scenarios
from game.wheel import spin

console = Console()


def pick(prompt: str, options: list[str]) -> int:
    for i, opt in enumerate(options, 1):
        console.print(f"  [bold cyan]{i}.[/] {opt}")
    n = IntPrompt.ask(prompt, choices=[str(i) for i in range(1, len(options) + 1)], show_choices=False)
    return n - 1


def choose_framework(frameworks: dict) -> str:
    console.print(Panel("Fate decides which ethical framework you must live by.", title="Your Ethics"))
    Prompt.ask("Press [bold]Enter[/] to spin the wheel", default="", show_default=False)
    key = spin(console, frameworks)
    fw = frameworks[key]
    console.print(Panel(f"[bold]{fw['name']}[/]\n{fw['summary']}", title="The wheel has spoken", border_style="green"))
    Prompt.ask("Press [bold]Enter[/] to begin", default="", show_default=False)
    return key


def play(state: GameState) -> None:
    console.print(Panel(state.scenario["intro"].strip(), title=state.scenario["title"]))
    while not state.finished:
        console.print()
        console.print(Panel(state.node["text"].strip()))
        idx = pick("What do you do?", [c["text"] for c in state.node["choices"]])
        state.choose(idx)
    console.print()
    console.print(Panel(state.node["text"].strip(), title="The End", border_style="magenta"))


def show_roadmap(state: GameState, frameworks: dict) -> None:
    console.rule("[bold]Your Roadmap: what happened, and what could have")
    for n, step in enumerate(state.history, 1):
        console.print(f"\n[bold]Step {n}:[/] {step.prompt.strip()}")
        for i, c in enumerate(step.choices):
            if i == step.picked:
                console.print(f"  [green]> YOU: {c['text']}[/]\n      [green]{c['outcome']}[/]")
            else:
                console.print(f"  [dim]  if instead: {c['text']}\n      {c['outcome']}[/]")

    scores = state.scores()
    table = Table(title="\nFramework Scores")
    table.add_column("Framework")
    table.add_column("Score", justify="right")
    table.add_column("Best possible", justify="right")
    for key, fw in frameworks.items():
        style = "bold yellow" if key == state.framework else ""
        table.add_row(fw["name"], str(scores.get(key, 0)), str(state.max_possible(key)), style=style)
    console.print(table)

    mine, best = scores.get(state.framework, 0), state.max_possible(state.framework)
    console.print(
        f"\nYou chose to play as [bold]{frameworks[state.framework]['name']}[/] "
        f"and scored [bold]{mine}[/] of a possible [bold]{best}[/] on your path."
    )


def main() -> None:
    console.clear()
    console.print(Panel.fit("[bold green]ETHICS TRAIL[/]\nA cybersecurity choose-your-own-adventure", border_style="green"))
    frameworks = load_frameworks()
    scenarios = load_scenarios()

    s_idx = 0 if len(scenarios) == 1 else pick("Scenario", [s["title"] for s in scenarios])
    state = GameState(scenarios[s_idx], choose_framework(frameworks))
    play(state)
    show_roadmap(state, frameworks)
