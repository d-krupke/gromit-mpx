# Gromit-MPX for StreamController

A [StreamController](https://github.com/StreamController/StreamController) plugin that
controls Gromit-MPX from a Stream Deck. Put a row of **pen presets** on the deck, like a pen
tray. Each key draws a sample of its pen: colour, width, and tool shape (squiggle, line,
rectangle, circle, eraser). Pressing a key switches Gromit's pen to it and starts drawing.

| Action | Runs | What it does |
|--------|------|--------------|
| **Pen Preset** | `gromit-mpx --pen "color=… width=… type=… arrow=… draw=…"` | Switches the main pen (what the stylus draws with no extra button), optionally entering Draw mode |
| Start/Quit Gromit-MPX | `gromit-mpx` / `--quit` | **Start** (play icon) while Gromit is stopped, **Quit** (power icon, green) while it runs |
| Draw/Mouse | `--toggle` | Shows the mode: **Drawing** (pencil, lit) or **Mouse** (pointer; the pen clicks normally). Pressing switches |
| Edit Pen (Control Panel) | `--edit` | Opens Gromit's control panel at the pointer; lit while it is open |
| Undo / Redo | `--undo` / `--redo` | |
| Clear Screen | `--clear` | |
| Show/Hide Drawing | `--visibility` | Lit, with a struck-through eye, while the drawing is hidden |

The keys follow Gromit's state even when it changes elsewhere (hotkey, tray, control panel):
while a Gromit page is on screen the plugin asks `gromit-mpx --status` about once a second
(about 30 ms each). While Gromit is not running, every key but Start is dimmed.

You do not need to press Start first. Any key pressed while Gromit is not running starts it
and shows **starting** until Gromit answers (about a second). Pen keys, Draw/Mouse and Edit
Pen then do their own job, so a pen key switches to that pen and starts drawing. Undo, Redo,
Clear and Show/Hide only start Gromit: on a fresh, empty Gromit they would do nothing, or
hide it again at once. Keys pressed while Gromit starts reach it in the order pressed.

## Requirements

`--pen`, `--edit` and `--status` are added by the Gromit-MPX in this repository. Upstream
releases do not have them; there, pen keys show **too old** or do nothing, and the keys
cannot show Gromit's state (Start/Quit then always offers Start). The other keys work with
any Gromit-MPX.

Gromit is started detached, so it keeps running after the key press. It still belongs to
StreamController's process group, so quitting StreamController may end it too, depending on
how StreamController was started. Start Gromit at login instead if you need it independent.

Each key runs the Gromit binary as a client, which forwards the request to the running
instance. Both the client and the running instance must be built from this repository.

## Install

```sh
cd integrations/streamcontroller
./install.sh              # symlink the plugin into StreamController's plugins dir
```

Restart StreamController. If your StreamController data directory is not the default
(`~/.var/app/com.core447.StreamController/data`), set `STREAMCONTROLLER_DATA`.

## Setup

1. Add any Gromit-MPX action to a key. The plugin settings open once. Set **Executable** to
   the `gromit-mpx` built from this repository, e.g. `<checkout>/build/gromit-mpx`. Leave it
   empty if that build is the `gromit-mpx` on your PATH. You can change it later under
   StreamController → Plugins → Gromit-MPX.
2. For each **Pen Preset** key, set:
   - colour, width (px) and tool: Pen, Line, Rect, Circle, Smooth, Orthogonal, Eraser or
     Recolor;
   - **Arrow**: an arrowhead at the stroke's end;
   - **Start drawing**: on by default, so the key also enters Draw mode;
   - an optional top label.

The pen chosen last from the deck gets a **white ring**, on every key that holds that pen.
Gromit does not report its pen, so the ring does not follow changes made in Gromit's own
panel. Pen changes last for the Gromit session; a restarted Gromit starts from its config
again.

## Key faces when something fails

For a few seconds the key turns red and shows a reason:

| Label | Meaning |
|-------|---------|
| not running | No Gromit-MPX instance is running (only seen if starting it did not help) |
| too old | The executable does not know `--pen`/`--edit`; use a build from this repository |
| not found | The configured executable does not exist |
| bad pen | Gromit rejected the pen spec (should not happen; see the log) |
| timeout | The running instance did not answer within 5 s, or a started one not within 8 s |

## Development

Run from `integrations/streamcontroller`:

```sh
uv run pytest -q          # logic, faces, client runner, keys, contract with src/penspec.c
uvx pre-commit run --all-files   # ruff, ty and zizmor, as pinned in ../../.pre-commit-config.yaml
```

`pre-commit install` once per clone runs the same hooks on each commit. CI runs them, the
tests and a lockfile audit in `.github/workflows/streamcontroller-integration.yml`.

Layout (`com_dkrupke_GromitMPX/`):

- `_logic.py` holds the pure decisions: settings → `Pen` → `--pen` spec, error labels.
- `_face.py` draws the key faces with PIL.
- `_gromit.py` runs the client off the UI thread.
- `_base.py` holds what every key shares: running a command, the error face, repainting
  after a page reload.
- `PenPreset.py` and `Commands.py` are the actions. `main.py` registers them and holds the
  plugin setting.

The pen spec grammar is defined in `src/penspec.h`. `tests/test_contract.py` checks that
the plugin agrees with it.

## License

GPL-3.0-or-later (see `LICENSE`). StreamController plugins run inside StreamController,
which is GPL-3.0. Gromit-MPX itself, in the rest of this repository, is GPL-2.0-or-later.
The plugin only runs Gromit as a separate program and does not link to it.
