# SPDX-License-Identifier: GPL-3.0-or-later
# harness.py — drive the Gromit keys in tests without StreamController or Gromit.
#
# Why: the keys' behaviour across each other (the active ring moves between keys) and over
# time (an error face holds, then clears) is not reachable from the pure tests. This installs
# stand-ins for the modules only StreamController provides (gi, loguru, src.*), records what
# each key draws, and replaces the Gromit client with a recorder. Created 2026-12-18.
#
# Use: `world = World(); key = world.pen(color="#ff0000"); key.on_ready(); key.on_key_down()`.

import sys
import types
import typing


class FakeActionBase:
    """The slice of StreamController's ActionBase the keys use; records what is drawn."""

    def __init__(self, *args, **kwargs):
        self._settings: dict = {}
        self.face: dict = {}
        self.deck_controller = None
        self.page = None
        self.plugin_base = kwargs.get("plugin_base")

    def get_settings(self) -> dict:
        return self._settings

    def set_settings(self, settings: dict) -> None:
        self._settings = settings

    def connect(self, signal=None, callback=None) -> None:
        pass

    def set_background_color(self, color) -> None:
        self.face["bg"] = color

    def set_media(self, image=None, media_path=None, size=None) -> None:
        self.face["media"] = image

    def set_top_label(self, text, **_) -> None:
        self.face["top"] = text

    def set_center_label(self, text, **_) -> None:
        self.face["center"] = text

    def set_bottom_label(self, text, **_) -> None:
        self.face["bottom"] = text


def _install_stubs() -> None:
    if "src.backend.PluginManager.ActionBase" in sys.modules:
        return

    class _Log:
        def __getattr__(self, _name):
            return lambda *a, **k: None

    gi = types.ModuleType("gi")
    vars(gi).update(require_version=lambda *a: None)
    repo = types.ModuleType("gi.repository")
    vars(repo).update(Adw=types.SimpleNamespace(), Gdk=types.SimpleNamespace(), Gtk=types.SimpleNamespace())
    loguru = types.ModuleType("loguru")
    vars(loguru).update(logger=_Log())
    action_base = types.ModuleType("src.backend.PluginManager.ActionBase")
    vars(action_base).update(ActionBase=FakeActionBase)
    for name, module in {
        "gi": gi,
        "gi.repository": repo,
        "loguru": loguru,
        "src": types.ModuleType("src"),
        "src.backend": types.ModuleType("src.backend"),
        "src.backend.PluginManager": types.ModuleType("src.backend.PluginManager"),
        "src.backend.PluginManager.ActionBase": action_base,
    }.items():
        sys.modules.setdefault(name, module)


class Clock:
    def __init__(self):
        self.now = 1000.0

    def monotonic(self) -> float:
        return self.now


class FakePlugin:
    def __init__(self, executable: str = ""):
        self.active_pen = None
        self.status: typing.Any = None  # a StatusPoller, set by World
        self._settings = {"executable": executable}

    def get_settings(self) -> dict:
        return self._settings


class World:
    """Keys of one plugin wired to a fake clock and a recording Gromit client."""

    def __init__(self, executable: str = "/opt/gromit-mpx"):
        _install_stubs()
        from com_dkrupke_GromitMPX import Commands, PenPreset, _base
        from com_dkrupke_GromitMPX._logic import Status
        from com_dkrupke_GromitMPX._status import StatusPoller

        self.base, self.pen_module, self.commands = _base, PenPreset, Commands
        self.clock = Clock()
        self.plugin = FakePlugin(executable)
        self.runs: list[list[str]] = []
        self.history: list[tuple[str, str]] = []  # ("start", exe) / ("run", option), in order
        self.fail = None  # exception the next client run raises
        self.start_fail = None  # exception the next start raises
        self.while_starting = None  # called while Gromit is starting, to look at the keys then
        self.state = Status(mode="off")  # what `--status` answers; running, not drawing
        self.polls = 0
        self.plugin.status = StatusPoller(fetch=self._fetch_status, run_async=self._run_now, clock=self.clock.monotonic)
        vars(_base).update(time=self.clock, run_gromit=self._run_gromit, start_gromit=self._start_gromit)
        vars(_base).update(run_async=self._run_now, run_in_order=self._run_now)

    def _run_gromit(self, argv: list[str]) -> None:
        self.runs.append(argv)
        self.history.append(("run", argv[-1]))
        if self.fail is not None:
            error, self.fail = self.fail, None
            raise error

    def _fetch_status(self):
        self.polls += 1
        return self.state

    def set_state(self, **fields) -> None:
        """Change what Gromit reports and let the keys hear of it (as a forced poll would)."""
        from com_dkrupke_GromitMPX._logic import Status

        self.state = Status(**fields)
        self.plugin.status.poll(force=True)

    def _start_gromit(self, executable: str) -> None:
        """Stands in for _gromit.start_gromit: Gromit is up (mode "off") once it returns."""
        from com_dkrupke_GromitMPX._logic import Status

        self.history.append(("start", executable))
        if self.while_starting is not None:
            self.while_starting()
        if self.start_fail is not None:
            error, self.start_fail = self.start_fail, None
            raise error
        self.state = Status(mode="off")

    @staticmethod
    def _run_now(func, on_done=None) -> None:
        try:
            result, error = func(), None
        except Exception as exc:  # noqa: BLE001 — mirrors run_async
            result, error = None, exc
        if on_done is not None:
            on_done(result, error)

    def pen(self, **settings):
        key = self.pen_module.PenPreset(plugin_base=self.plugin)
        key.set_settings(dict(settings))
        key.on_ready()
        return key

    def command(self, cls_name: str):
        key = getattr(self.commands, cls_name)(plugin_base=self.plugin)
        key.on_ready()
        return key

    def advance(self, seconds: float) -> None:
        self.clock.now += seconds
