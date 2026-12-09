"""The framework wheel: spins at the start of the game to assign the player a framework."""
import math
import random
import sys
import time

from rich.console import Console, Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from game.engine import DATA_DIR

QUOTE = "For us as Latter-day Saints, overarching all other concerns is the fact that gambling is morally wrong."
ATTRIBUTION = "D. Todd Christofferson"

SLOT_COLORS = ["bright_red", "bright_blue", "bright_green"]
WIDTH, HEIGHT = 48, 13
READ_DELAY = 5  # seconds to read the reminder before the game moves on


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
        # Only the wheel shows while it spins. Each frame moves the cursor back up
        # and redraws the wheel in place.
        wheel_lines = HEIGHT + 2  # canvas + 2 border lines
        console.clear()
        console.show_cursor(False)
        try:
            console.print(_wheel(labels, 0))
            for i in range(1, steps + 1):
                _redraw(console, _wheel(labels, i % len(slots)), wheel_lines)
                time.sleep(0.03 + 0.4 * (i / steps) ** 3)  # slow down toward the end
            # Landed: draw the final wheel again with the reminder box beside it.
            _redraw(console, _landed(console, _wheel(labels, pos, landed=True)), wheel_lines)
        finally:
            console.show_cursor(True)
        time.sleep(READ_DELAY)  # time to read the quote before the next box appears
        _discard_typed_keys()
    else:  # not a real terminal (e.g. piped input): skip the animation
        console.print(_landed(console, _wheel(labels, pos, landed=True)))

    return slots[pos]


def _landed(console: Console, wheel: Panel):
    """Wheel with the reminder box on its right, or underneath if the window is too narrow."""
    if console.width >= 2 * (WIDTH + 4) + 2:
        grid = Table.grid(padding=(0, 2))
        grid.add_row(wheel, reminder_box())
        return grid
    return Group(wheel, reminder_box())


def _discard_typed_keys() -> None:
    """Drop any Enter presses made during the animation or reading pause, so they don't skip the next screen."""
    try:
        import termios  # Linux/macOS only; the Docker container is Linux

        termios.tcflush(sys.stdin, termios.TCIFLUSH)
    except Exception:  # Windows, or stdin isn't a terminal: nothing to discard
        pass


def _redraw(console: Console, renderable, up: int) -> None:
    console.file.write(f"\x1b[{up}A\r")  # cursor back up to the wheel's first line
    console.print(renderable)
    console.file.flush()
