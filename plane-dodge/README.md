# 8-Bit Plane Dodge

A fullscreen Pygame game where you pilot a plane through increasingly difficult
obstacle stages and try to land at the airport.

## Run

```bash
python -m pip install -r requirements.txt
python main.py
```

You can also launch it from the repository root with `python snake.py`.

## Controls

- Hold **Shift** to thrust forward.
- Use **Up/Down** to change altitude.
- Use **Left/Right** to bank and avoid obstacles.
- Press **Space** or **Enter** to start or retry; **Esc** quits.

The best score is kept for the current game session, as in the original
single-file version. Plane sprites are generated in code; `assets/` is reserved
for future external assets.

## Project layout

- `main.py`: application entry point
- `settings.py`: display setup, constants, and fonts
- `game.py`: game loop and state updates
- `player.py`: plane sprites and initial player state
- `obstacles.py`: obstacle geometry and spawning
- `renderer.py`: scene and obstacle drawing
- `ui.py`: menus, HUD, and text drawing
- `storage.py`: in-session high-score tracking
- `tests/`: focused module tests
