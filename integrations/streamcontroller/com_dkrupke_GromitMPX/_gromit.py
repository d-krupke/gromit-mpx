# SPDX-License-Identifier: GPL-3.0-or-later
# _gromit.py — run the Gromit-MPX client binary off the UI thread.
#
# What / why: every key works by running `gromit-mpx <option>` as a short-lived client that
# forwards the request to the running instance over an X selection. It needs DISPLAY (Gromit
# runs on XWayland), which StreamController inherits from the session. A client normally
# returns within milliseconds; the timeout only guards against a hung instance, which would
# otherwise leave the client waiting forever. Created 2026-12-18 with the plugin.
#
# Start is the exception: `gromit-mpx` without options becomes the main instance and keeps
# running, so spawn_gromit launches it detached and only watches the first moments for an
# early failure. (With an instance already running it exits at once, which is fine too.)

import subprocess
import tempfile
import threading

from ._logic import Status, failure_label, parse_status, status_argv

TIMEOUT = 5.0  # seconds
STARTUP_GRACE = 1.0  # seconds a started Gromit may still fail before we call it running
STATUS_TIMEOUT = 2.0  # seconds; a status poll must never pile up behind a hung instance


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


def spawn_gromit(argv: list[str]) -> None:
    """Start Gromit detached, in its own session so it outlives this key press."""
    # stderr goes to an unlinked temp file, not a pipe: a long-running Gromit writing to a
    # pipe nobody reads would block once the pipe buffer fills.
    with tempfile.TemporaryFile(mode="w+") as err:
        try:
            proc = subprocess.Popen(
                argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=err, start_new_session=True
            )
        except FileNotFoundError as exc:
            raise GromitError("not found", f"{argv[0]}: {exc}") from exc
        try:
            returncode = proc.wait(timeout=STARTUP_GRACE)
        except subprocess.TimeoutExpired:
            return  # still running: the main instance is up
        if returncode != 0:
            err.seek(0)
            stderr = err.read()
            raise GromitError(failure_label(returncode, stderr), stderr.strip() or f"exit {returncode}")


def run_async(func, on_done=None) -> None:
    """Run `func()` on a daemon thread; call on_done(result, error) when it finishes."""

    def _worker() -> None:
        result, error = None, None
        try:
            result = func()
        except Exception as exc:  # noqa: BLE001 — surface any failure to the callback
            error = exc
        if on_done is not None:
            on_done(result, error)

    threading.Thread(target=_worker, name="gromit-client", daemon=True).start()
