# SPDX-License-Identifier: GPL-3.0-or-later
# _base.py — what every Gromit-MPX key shares: running a client command, an error face that
# holds for a few seconds, repainting after a page reload, and following Gromit's state.
#
# Created 2026-12-18 with the plugin. Subclasses implement `_paint()` (draw the normal face)
# and call `_run(argv, on_success)` from `on_key_down`. Decisions stay in _logic.py, drawing
# in _face.py; this file is StreamController glue only. Gromit's state comes from the
# plugin's shared StatusPoller (`plugin_base.status`, see _status.py).

import time

from loguru import logger
from src.backend.PluginManager.ActionBase import ActionBase
from src.Signals.Signals import ChangePage

from ._gromit import GromitError, run_async, run_gromit, spawn_gromit
from ._logic import resolve_executable

ERROR_HOLD = 4.0  # seconds an error face stays before the normal face returns
_BG_ERROR = [120, 30, 30, 255]
_BG_NONE = [0, 0, 0, 0]
_ERROR_TEXT = [255, 255, 255, 255]


class GromitKey(ActionBase):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._error_until = float("-inf")
        self._showing_error = False

    # --- lifecycle ---------------------------------------------------------

    def on_ready(self) -> None:
        self.plugin_base.status.subscribe(self)
        self.plugin_base.status.poll()
        self._paint(force=True)
        # The lock screen reloads the page reusing this object without calling on_ready again.
        self.connect(signal=ChangePage, callback=self._on_page_changed)

    def on_tick(self) -> None:
        self.plugin_base.status.poll()
        if self._showing_error:
            if time.monotonic() < self._error_until:
                return
            self._clear_error()
        self._paint(force=False)

    def _on_page_changed(self, controller=None, old_path=None, new_path=None) -> None:
        if controller is not self.deck_controller:
            return
        if self.page is not None and new_path is not None and new_path != self.page.json_path:
            return
        self._paint(force=True)

    def _on_status(self, _status) -> None:
        if not self._showing_error:
            self._paint(force=False)

    # --- for subclasses ----------------------------------------------------

    def _paint(self, force: bool) -> None:
        raise NotImplementedError

    def _executable(self) -> str:
        return resolve_executable((self.plugin_base.get_settings() or {}).get("executable"))

    def _run(self, argv: list[str], on_success=None, spawn: bool = False) -> None:
        """Run the client off the UI thread; `spawn` for a Gromit that keeps running (Start)."""
        logger.debug(f"[gromit] running {argv}")
        runner = spawn_gromit if spawn else run_gromit

        def done(_result, error) -> None:
            if error is None:
                if self._showing_error:
                    self._clear_error()
                if on_success is not None:
                    on_success()
                self.plugin_base.status.poll(force=True)  # the press may have changed the mode
                return
            label = error.label if isinstance(error, GromitError) else "error"
            logger.error(f"[gromit] {argv[1:]} failed ({label}): {error}")
            self._show_error(label)

        run_async(lambda: runner(argv), on_done=done)

    # --- error face --------------------------------------------------------

    def _show_error(self, label: str) -> None:
        self._showing_error = True
        self._error_until = time.monotonic() + ERROR_HOLD
        self.set_background_color(_BG_ERROR)
        self.set_center_label(label, color=_ERROR_TEXT, font_size=16)

    def _clear_error(self) -> None:
        self._showing_error = False
        self.set_background_color(_BG_NONE)
        self.set_center_label("")
        self._paint(force=True)
