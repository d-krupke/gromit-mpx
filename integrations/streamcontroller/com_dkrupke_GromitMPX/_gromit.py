# SPDX-License-Identifier: GPL-3.0-or-later
# _gromit.py — run the Gromit-MPX client binary off the UI thread.
#
# What / why: every key works by running `gromit-mpx <option>` as a short-lived client that
# forwards the request to the running instance over an X selection. It needs DISPLAY (Gromit
# runs on XWayland), which StreamController inherits from the session. A client normally
# returns within milliseconds; the timeout only guards against a hung instance, which would
# otherwise leave the client waiting forever. Created 2026-12-18 with the plugin.

import subprocess
import threading

from ._logic import failure_label

TIMEOUT = 5.0  # seconds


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
