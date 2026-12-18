# SPDX-License-Identifier: GPL-3.0-or-later
# _status.py — one shared, rate-limited view of Gromit-MPX's state for all keys.
#
# What / why: the toggle keys show whether Gromit runs and whether it draws. That state also
# changes outside the deck (hotkey, tray, control panel), so it is asked from Gromit
# (`gromit-mpx --status`, ~30 ms) rather than tracked here. Every key calls poll() from its
# tick, and StreamController only ticks the keys of the page on screen, so Gromit is asked
# at most once per INTERVAL and only while a Gromit page is shown. After a key press,
# poll(force=True) asks at once so the deck follows the press without a tick's delay.
# Created 2026-12-18.
#
# Keys subscribe and get `_on_status(status)` when the state changes. Subscribers are held
# weakly: StreamController recreates key objects on page reloads without telling the old
# ones. Pure apart from the injected fetch/run_async/clock, so it is tested without Gromit.

import math
import threading
import time
import weakref
from collections.abc import Callable

from ._logic import Status

INTERVAL = 0.9  # seconds; just under StreamController's 1 s tick so each tick may poll


class StatusPoller:
    def __init__(self, fetch: Callable[[], Status], run_async, clock=time.monotonic, interval: float = INTERVAL):
        self.current = Status()
        self._fetch, self._run_async, self._clock, self._interval = fetch, run_async, clock, interval
        self._lock = threading.Lock()
        self._last = -math.inf
        self._busy = False
        self._again = False  # a forced poll arrived while one was running
        self._subscribers: weakref.WeakSet = weakref.WeakSet()

    def subscribe(self, key) -> None:
        """`key._on_status(status)` is called (from a worker thread) whenever the state changes."""
        self._subscribers.add(key)

    def poll(self, force: bool = False) -> None:
        """Ask Gromit unless it was asked within INTERVAL; `force` asks now (or right after)."""
        with self._lock:
            if self._busy:
                self._again = self._again or force
                return
            now = self._clock()
            if not force and now - self._last < self._interval:
                return
            self._busy, self._last = True, now
        self._run_async(self._fetch, on_done=self._done)

    def _done(self, result, error) -> None:
        status = result if error is None and isinstance(result, Status) else Status()
        with self._lock:
            self._busy = False
            again, self._again = self._again, False
            changed = status != self.current
            self.current = status
        if changed:
            for key in list(self._subscribers):
                key._on_status(status)
        if again:
            self.poll(force=True)
