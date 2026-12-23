# SPDX-License-Identifier: GPL-3.0-or-later
# test_client.py — com_dkrupke_GromitMPX/_gromit.run_gromit against real (fake) executables.
#
# Why: the key's error label comes from how the subprocess fails; these run actual child
# processes so a missing binary, a non-zero exit and a hung client are each mapped. Starting
# Gromit is tested the same way, against a shell script that answers `--status`.

import stat
import threading
import time

import pytest

from com_dkrupke_GromitMPX import _gromit
from com_dkrupke_GromitMPX._gromit import GromitError, fetch_status, run_gromit, run_in_order, start_gromit
from com_dkrupke_GromitMPX._logic import Status


def script(tmp_path, body: str) -> str:
    path = tmp_path / "gromit-mpx"
    path.write_text("#!/bin/sh\n" + body + "\n")
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return str(path)


def test_success_returns_quietly(tmp_path):
    run_gromit([script(tmp_path, "exit 0"), "--undo"])


def test_missing_binary(tmp_path):
    with pytest.raises(GromitError) as info:
        run_gromit([str(tmp_path / "nope"), "--undo"])
    assert info.value.label == "not found"


def test_no_running_instance(tmp_path):
    exe = script(tmp_path, "echo 'Unknown Option for Gromit-MPX startup: \"--pen\"' >&2; exit 1")
    with pytest.raises(GromitError) as info:
        run_gromit([exe, "--pen", "color=#fff"])
    assert info.value.label == "not running"
    assert "startup" in str(info.value)  # the full stderr goes to the log


def test_hung_client_times_out(tmp_path, monkeypatch):
    monkeypatch.setattr(_gromit, "TIMEOUT", 0.2)
    with pytest.raises(GromitError) as info:
        run_gromit([script(tmp_path, "exec sleep 5"), "--toggle"])
    assert info.value.label == "timeout"


def fake_gromit(tmp_path, startup: str, status: str = "") -> str:
    """A Gromit whose `--status` says "off" once `$dir/up` exists and "stopped" before.

    `startup` is what a launch (no options) does; every launch is logged to `$dir/launches`.
    `status` replaces the `--status` answer, e.g. to mimic a Gromit that cannot tell.
    """
    answer = status or '[ -e "$dir/up" ] && echo "mode=off visible=yes" || echo "mode=stopped"; exit 0'
    return script(
        tmp_path,
        f'dir=$(dirname "$0")\nif [ "$1" = --status ]; then {answer}; fi\necho x >> "$dir/launches"\n{startup}',
    )


def launches(tmp_path) -> int:
    log = tmp_path / "launches"
    return len(log.read_text().splitlines()) if log.exists() else 0


def test_start_returns_once_gromit_answers_as_running(tmp_path):
    # The caller sends its option right after; returning before Gromit owns its control
    # selection would make that option fail with "not running".
    exe = fake_gromit(tmp_path, 'sleep 0.3; touch "$dir/up"; exec sleep 2')
    start_gromit(exe)
    assert (tmp_path / "up").exists()
    assert launches(tmp_path) == 1


def test_start_leaves_a_running_gromit_alone(tmp_path):
    exe = fake_gromit(tmp_path, "exit 0")
    (tmp_path / "up").touch()
    start_gromit(exe)
    assert launches(tmp_path) == 0


def test_presses_at_the_same_moment_start_one_gromit(tmp_path):
    # Two keys pressed together while Gromit is stopped must not start two instances.
    exe = fake_gromit(tmp_path, 'sleep 0.3; touch "$dir/up"; exec sleep 2')
    errors = []

    def press() -> None:
        try:
            start_gromit(exe)
        except GromitError as exc:
            errors.append(exc)

    threads = [threading.Thread(target=press) for _ in range(3)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert errors == []
    assert launches(tmp_path) == 1


def test_start_tolerates_another_instance_winning_the_race(tmp_path):
    # Started from the tray at the same time: our launch finds it running and exits 0.
    start_gromit(fake_gromit(tmp_path, 'touch "$dir/up"; exit 0'))


def test_start_reports_an_early_failure(tmp_path):
    with pytest.raises(GromitError) as info:
        start_gromit(fake_gromit(tmp_path, "echo 'cannot open display' >&2; exit 1"))
    assert info.value.label == "error"
    assert "cannot open display" in str(info.value)


def test_start_missing_binary(tmp_path):
    with pytest.raises(GromitError) as info:
        start_gromit(str(tmp_path / "nope"))
    assert info.value.label == "not found"


def test_start_gives_up_on_a_gromit_that_never_comes_up(tmp_path, monkeypatch):
    monkeypatch.setattr(_gromit, "READY_TIMEOUT", 0.3)
    with pytest.raises(GromitError) as info:
        start_gromit(fake_gromit(tmp_path, "exec sleep 2"))
    assert info.value.label == "timeout"


def test_start_trusts_a_gromit_without_status_after_the_grace(tmp_path, monkeypatch):
    # An upstream Gromit cannot answer --status; still alive after the grace means it started.
    monkeypatch.setattr(_gromit, "STARTUP_GRACE", 0.2)
    start_gromit(fake_gromit(tmp_path, "exec sleep 2", status="exit 1"))
    assert launches(tmp_path) == 1


def test_start_with_a_gromit_without_status_already_running(tmp_path):
    # The upstream launch exits 0 because an instance runs; that must not wait for a timeout.
    start_gromit(fake_gromit(tmp_path, "exit 0", status="exit 1"))
    assert launches(tmp_path) == 1


def test_start_reports_a_gromit_that_exits_without_starting(tmp_path, monkeypatch):
    # Exit 0 while --status still says stopped: it gave up (e.g. no display). Report its
    # stderr at once instead of waiting out READY_TIMEOUT and saying "timeout".
    monkeypatch.setattr(_gromit, "READY_TIMEOUT", 30)
    began = time.monotonic()
    with pytest.raises(GromitError) as info:
        start_gromit(fake_gromit(tmp_path, "echo 'cannot open display' >&2; exit 0"))
    assert time.monotonic() - began < 5
    assert "cannot open display" in str(info.value)


def test_presses_run_in_the_order_they_came():
    # A pen pressed, then Draw/Mouse, both while Gromit starts: Gromit must get them in
    # that order, or the toggle lands first and the pen's draw mode undoes it.
    order, finished = [], threading.Event()

    def slow() -> None:
        time.sleep(0.2)
        order.append("pen")

    run_in_order(slow)
    run_in_order(lambda: order.append("toggle"), on_done=lambda *_: finished.set())
    assert finished.wait(5)
    assert order == ["pen", "toggle"]


def test_a_failing_press_does_not_hold_up_the_next():
    errors, finished = [], threading.Event()

    def broken() -> None:
        raise GromitError("timeout")

    run_in_order(broken, on_done=lambda _r, error: errors.append(error))
    run_in_order(lambda: None, on_done=lambda *_: finished.set())
    assert finished.wait(5)
    assert [e.label for e in errors] == ["timeout"]


def test_fetch_status_reads_the_line(tmp_path):
    exe = script(tmp_path, '[ "$1" = --status ] && echo "mode=draw visible=yes"')
    assert fetch_status(exe) == Status(mode="draw", visible=True)


def test_fetch_status_is_unknown_when_gromit_cannot_tell(tmp_path):
    # An upstream Gromit-MPX rejects --status; a missing binary or a hang must not raise.
    assert fetch_status(script(tmp_path, "echo 'Unknown Option' >&2; exit 1")) == Status()
    assert fetch_status(str(tmp_path / "nope")) == Status()


def test_fetch_status_gives_up_on_a_hung_instance(tmp_path, monkeypatch):
    monkeypatch.setattr(_gromit, "STATUS_TIMEOUT", 0.2)
    assert fetch_status(script(tmp_path, "sleep 5")) == Status()
