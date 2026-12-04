from game.main import console, main

try:
    main()
except (KeyboardInterrupt, EOFError):
    console.print("\n[dim]Goodbye.[/]")
