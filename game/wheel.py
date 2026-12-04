"""The framework wheel: spins at the start of the game to assign the player a framework."""
import math
import random
import time

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from game.engine import DATA_DIR

QUOTE = "For us as Latter-day Saints, overarching all other concerns is the fact that gambling is morally wrong."
ATTRIBUTION = "D. Todd Christofferson"

SLOT_COLORS = ["bright_red", "bright_blue", "bright_green"]
WIDTH, HEIGHT = 48, 13


def reminder_box() -> Panel:
    """Small portrait on the left, quote on the right."""
    art = Text((DATA_DIR / "art" / "reminder_portrait.txt").read_text(encoding="utf-8").rstrip("\n"), style="grey70")
    quote = Text.assemble(
        ("“" + QUOTE + "”\n\n", "italic"), ("— " + ATTRIBUTION, "bold"), justify="center"
    )
    grid = Table.grid(padding=(0, 2))
    grid.add_column(width=24)
    grid.add_column(width=22, vertical="middle")
    grid.add_row(art, quote)
    return Panel(grid, title="[bold yellow]A Friendly Reminder", border_style="yellow", width=WIDTH + 4)


def _wheel(labels: list[str], active: int, landed: bool = False) -> Panel:
    """Draw the wheel as a character canvas: a dotted rim with labels around it."""
    cx, cy = WIDTH // 2, HEIGHT // 2
    cells = [[(" ", "")] * WIDTH for _ in range(HEIGHT)]

    for deg in range(0, 360, 4):  # rim
        a = math.radians(deg)
        x, y = round(cx + 22 * math.cos(a)), round(cy + 5.6 * math.sin(a))
        if 0 <= x < WIDTH and 0 <= y < HEIGHT:
            cells[y][x] = ("·", "grey50")

    n = len(labels)
    for i, label in enumerate(labels):  # slots, clockwise from the top
        a = math.radians(-90 + 360 * i / n)
        x, y = round(cx + 13 * math.cos(a)), round(cy + 3.6 * math.sin(a))
        color = SLOT_COLORS[i % len(SLOT_COLORS)]
        style = f"bold reverse {color}" if i == active else color
        if i == active and landed:
            style += " blink"
        start = x - len(label) // 2
        for j, ch in enumerate(label):
            cells[y][start + j] = (ch, style)

    hub = "SPIN"
    for j, ch in enumerate(hub):
        cells[cy][cx - len(hub) // 2 + j] = (ch, "bold yellow")

    text = Text()
    for row in cells:
        for ch, style in row:
            text.append(ch, style)
        text.append("\n")
    text.rstrip()
    return Panel(text, title="[bold]The Wheel of Ethics", border_style="cyan", width=WIDTH + 4)


def spin(console: Console, frameworks: dict) -> str:
    """Spin the wheel and return the key of the framework it lands on."""
    keys = list(frameworks)
    slots = keys * 2  # each framework appears twice around the wheel
    labels = [frameworks[k]["name"] for k in slots]
    target = random.randrange(len(slots))
    steps = len(slots) * random.randint(3, 4) + target
    pos = target

    if console.is_terminal:
        # Wheel on top, reminder underneath. To keep the picture from flickering,
        # each frame moves the cursor up and redraws only the wheel's lines.
        reminder = reminder_box()
        below = len(console.render_lines(reminder, console.options, pad=False))
        above = HEIGHT + 2 + below  # wheel panel = canvas + 2 border lines
        console.clear()
        console.show_cursor(False)
        try:
            console.print(_wheel(labels, 0))
            console.print(reminder)
            for i in range(1, steps + 1):
                _redraw(console, _wheel(labels, i % len(slots), landed=(i == steps)), above, below)
                time.sleep(0.03 + 0.4 * (i / steps) ** 3)  # slow down toward the end
        finally:
            console.show_cursor(True)
    else:  # not a real terminal (e.g. piped input): skip the animation
        console.print(_wheel(labels, pos, landed=True))
        console.print(reminder_box())

    return slots[pos]


def _redraw(console: Console, wheel: Panel, up: int, down: int) -> None:
    console.file.write(f"\x1b[{up}A\r")  # cursor up to the wheel's first line
    console.print(wheel)
    console.file.write(f"\x1b[{down}B\r")  # back down past the reminder
    console.file.flush()
