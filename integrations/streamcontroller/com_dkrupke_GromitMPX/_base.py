# SPDX-License-Identifier: GPL-3.0-or-later
# _base.py — what every Gromit-MPX key shares: running a client command (starting Gromit
# first when it is not running), an error face that holds for a few seconds, repainting
# whenever the page is shown, and following Gromit's state.
#
# Created 2026-12-18 with the plugin; starting on any press added 2026-12-23, because a key
# that only answered "not running" looked dead. Subclasses implement `_paint()` (draw the
# normal face) and call `_run(argv, on_success)` (or `_start()`) from `on_key_down`.
# Decisions stay in _logic.py, drawing in _face.py; this file is StreamController glue only.
# Gromit's state comes from the plugin's shared StatusPoller (`plugin_base.status`, see
# _status.py).

import time

from loguru import logger
from src.backend.PluginManager.ActionBase import ActionBase

from ._gromit import GromitError, run_gromit, run_in_order, start_gromit
from ._logic import NOTHING, START_THEN_SEND, resolve_executable

ERROR_HOLD = 4.0  # seconds an error face stays before the normal face returns
_BG_ERROR = [120, 30, 30, 255]
_BG_STARTING = [45, 45, 45, 255]
_BG_NONE = [0, 0, 0, 0]
_NOTICE_TEXT = [255, 255, 255, 255]


class GromitKey(ActionBase):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._error_until = float("-inf")
        self._showing_error = False
        self._starting = False  # "starting" face up while Gromit comes up for this press

    # --- lifecycle ---------------------------------------------------------

    def on_ready(self) -> None:
        self.plugin_base.status.subscribe(self)
        self.plugin_base.status.poll()
        self._paint(force=True)

    def on_update(self) -> None:
        # Every time the page is shown (page switch, lock screen), StreamController reuses this
        # object, wipes the key's image and labels, then calls on_update. No ticks ran while
        # the page was hidden, so this poll goes out at once; the answer repaints via _on_status.
        if self._showing_error or self._starting:
            self._showing_error = self._starting = False
            self.set_center_label("")
        self.plugin_base.status.poll()
        self._paint(force=True)

    def on_tick(self) -> None:
        self.plugin_base.status.poll()
        if self._starting:
            return  # the press clears the notice when Gromit is up
        if self._showing_error:
            if time.monotonic() < self._error_until:
                return
            self._clear_notice()
        self._paint(force=False)

    def _on_status(self, _status) -> None:
        if not (self._showing_error or self._starting):
            self._paint(force=False)

    # --- for subclasses ----------------------------------------------------

    def _paint(self, force: bool) -> None:
        raise NotImplementedError

    def _executable(self) -> str:
        return resolve_executable((self.plugin_base.get_settings() or {}).get("executable"))

    def _run(self, argv: list[str], on_success=None, if_stopped: str = START_THEN_SEND) -> None:
        """Send a client option off the UI thread; `if_stopped` (_logic.if_stopped) says what
        to do instead while Gromit is not running: start it, then send; only start it; nothing.

        Gromit last seen stopped: act on that at once. Otherwise send, and only if that
        answers "not running" (Gromit quit since the last poll) act on `if_stopped`.
        """
        believed_stopped = self.plugin_base.status.current.mode == "stopped"

        def press() -> None:
            if not believed_stopped:
                try:
                    run_gromit(argv)
                    return
                except GromitError as error:
                    if error.label != "not running":
                        raise
            if if_stopped == NOTHING:
                return  # e.g. quit: already done
            self._start_gromit(argv[0])
            if if_stopped == START_THEN_SEND:
                run_gromit(argv)

        self._press(press, argv[1:], on_success)

    def _start(self) -> None:
        """Start Gromit and send nothing else (the Start key)."""
        executable = self._executable()
        self._press(lambda: self._start_gromit(executable), ["start"])

    def _start_gromit(self, executable: str) -> None:
        # Runs on the worker thread; the key says "starting" while Gromit comes up (~1 s).
        logger.info(f"[gromit] starting {executable}")
        self._show_starting()
        start_gromit(executable)

    def _press(self, work, what: list[str], on_success=None) -> None:
        logger.debug(f"[gromit] pressed: {what}")

        def done(_result, error) -> None:
            if error is None:
                if self._showing_error or self._starting:
                    self._clear_notice()
                if on_success is not None:
                    on_success()
                self.plugin_base.status.poll(force=True)  # the press may have changed the mode
                return
            label = error.label if isinstance(error, GromitError) else "error"
            logger.error(f"[gromit] {what} failed ({label}): {error}")
            self._show_error(label)

        run_in_order(work, on_done=done)  # presses reach Gromit in the order they were made

    # --- notices: starting, error ------------------------------------------

    def _show_starting(self) -> None:
        self._showing_error = False  # a failure from an earlier press is no longer the news
        self._starting = True
        self.set_background_color(_BG_STARTING)
        self.set_center_label("starting", color=_NOTICE_TEXT, font_size=16)

    def _show_error(self, label: str) -> None:
        self._starting = False
        self._showing_error = True
        self._error_until = time.monotonic() + ERROR_HOLD
        self.set_background_color(_BG_ERROR)
        self.set_center_label(label, color=_NOTICE_TEXT, font_size=16)

    def _clear_notice(self) -> None:
        self._showing_error = self._starting = False
        self.set_background_color(_BG_NONE)
        self.set_center_label("")
        self._paint(force=True)
