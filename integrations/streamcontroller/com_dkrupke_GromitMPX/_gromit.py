# SPDX-License-Identifier: GPL-3.0-or-later
# _gromit.py — run the Gromit-MPX client binary off the UI thread.
#
# What / why: every key works by running `gromit-mpx <option>` as a short-lived client that
# forwards the request to the running instance over an X selection. It needs DISPLAY (Gromit
# runs on XWayland), which StreamController inherits from the session. A client normally
# returns within milliseconds; the timeout only guards against a hung instance, which would
# otherwise leave the client waiting forever. Created 2026-12-18 with the plugin.
#
# Starting is the exception: `gromit-mpx` without options becomes the main instance and keeps
# running, so start_gromit launches it detached and returns once `--status` says it runs. Any
# key uses it when Gromit is not running (then sends its own option), not only Start.
#
# Key presses run through run_in_order, one worker in press order, so a pen pressed before
# Draw/Mouse reaches Gromit first even when both wait for it to start. Status polls run
# beside them (run_async).

import queue
import subprocess
import tempfile
import threading
import time
import traceback

from ._logic import Status, failure_label, parse_status, start_argv, status_argv

TIMEOUT = 5.0  # seconds
STARTUP_GRACE = 1.0  # seconds a started Gromit may still fail before we call it running
STATUS_TIMEOUT = 2.0  # seconds; a status poll must never pile up behind a hung instance
READY_TIMEOUT = 8.0  # seconds a started Gromit has to answer as running
READY_POLL = 0.1  # seconds between `--status` asks while it starts

_START_LOCK = threading.Lock()  # keys pressed together while Gromit is stopped start it once


class GromitError(Exception):
    """A failed client run. `label` is key-sized; str(error) holds the detail for the log."""

    def __init__(self, label: str, detail: str = ""):
        super().__init__(detail or label)
        self.label = label


def run_gromit(argv: list[str]) -> None:
    try:
        proc = subprocess.run(
            argv, check=False, capture_output=True, text=True, timeout=TIMEOUT, stdin=subprocess.DEVNULL
        )
    except FileNotFoundError as exc:
        raise GromitError("not found", f"{argv[0]}: {exc}") from exc
    except subprocess.TimeoutExpired as exc:
        raise GromitError("timeout", f"{' '.join(argv)} did not return within {TIMEOUT}s") from exc
    if proc.returncode != 0:
        raise GromitError(failure_label(proc.returncode, proc.stderr), proc.stderr.strip())


def fetch_status(executable: str) -> Status:
    """Gromit's state from `gromit-mpx --status`; "unknown" if the binary cannot tell."""
    try:
        proc = subprocess.run(
            status_argv(executable),
            check=False,
            capture_output=True,
            text=True,
            timeout=STATUS_TIMEOUT,
            stdin=subprocess.DEVNULL,
        )
    except (OSError, subprocess.TimeoutExpired):
        return Status()
    if proc.returncode != 0:  # e.g. a Gromit-MPX without --status
        return Status()
    return parse_status(proc.stdout)


def start_gromit(executable: str) -> None:
    """Start Gromit unless it runs, and return once it answers as running.

    Waiting matters: the caller sends its own option next, and an option sent before the new
    instance owns its control selection fails with "not running". A Gromit that cannot
    answer `--status` (upstream) counts as started once it survived STARTUP_GRACE.
    """
    with _START_LOCK:
        if fetch_status(executable).running:
            return  # running already, or started by a key pressed a moment earlier
        # stderr goes to an unlinked temp file, not a pipe: a long-running Gromit writing to
        # a pipe nobody reads would block once the pipe buffer fills.
        with tempfile.TemporaryFile(mode="w+") as err:
            started = time.monotonic()
            try:
                proc = subprocess.Popen(
                    start_argv(executable),
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=err,
                    start_new_session=True,  # outlives this key press
                )
            except FileNotFoundError as exc:
                raise GromitError("not found", f"{executable}: {exc}") from exc
            while True:
                returncode = proc.poll()  # 0: another instance won the race, which is fine
                if returncode not in (None, 0):
                    err.seek(0)
                    stderr = err.read()
                    raise GromitError(failure_label(returncode, stderr), stderr.strip() or f"exit {returncode}")
                status = fetch_status(executable)
                elapsed = time.monotonic() - started
                if status.running:
                    return
                if status.mode == "unknown" and (returncode == 0 or elapsed >= STARTUP_GRACE):
                    return  # a Gromit without --status: it exited for a running one, or it lives
                if returncode == 0:  # it exited, yet nothing runs: it gave up without starting
                    err.seek(0)
                    raise GromitError("error", err.read().strip() or f"{executable} exited without starting")
                if elapsed >= READY_TIMEOUT:
                    raise GromitError("timeout", f"{executable} started but did not answer within {READY_TIMEOUT}s")
                time.sleep(READY_POLL)


def run_async(func, on_done=None) -> None:
    """Run `func()` on a daemon thread; call on_done(result, error) when it finishes."""
    threading.Thread(target=_call, args=(func, on_done), name="gromit-client", daemon=True).start()


_presses: queue.SimpleQueue = queue.SimpleQueue()
_presses_lock = threading.Lock()
_presses_worker: threading.Thread | None = None


def run_in_order(func, on_done=None) -> None:
    """Like run_async, but one at a time in the order called: key presses reach Gromit in
    the order they were made, also when some of them wait for Gromit to start."""
    global _presses_worker
    _presses.put((func, on_done))
    with _presses_lock:
        if _presses_worker is None or not _presses_worker.is_alive():
            _presses_worker = threading.Thread(target=_drain_presses, name="gromit-presses", daemon=True)
            _presses_worker.start()


def _drain_presses() -> None:
    while True:
        func, on_done = _presses.get()
        _call(func, on_done)


def _call(func, on_done) -> None:
    result, error = None, None
    try:
        result = func()
    except Exception as exc:  # noqa: BLE001 — surface any failure to the callback
        error = exc
    if on_done is not None:
        try:
            on_done(result, error)
        except Exception:  # noqa: BLE001 — a broken callback must not end the press worker
            traceback.print_exc()
