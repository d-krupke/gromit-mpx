# SPDX-License-Identifier: GPL-3.0-or-later
# test_client.py — com_dkrupke_GromitMPX/_gromit.run_gromit against real (fake) executables.
#
# Why: the key's error label comes from how the subprocess fails; these run actual child
# processes so a missing binary, a non-zero exit and a hung client are each mapped.

import stat

import pytest

from com_dkrupke_GromitMPX import _gromit
from com_dkrupke_GromitMPX._gromit import GromitError, fetch_status, run_gromit, spawn_gromit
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


def test_spawn_returns_while_gromit_keeps_running(tmp_path, monkeypatch):
    # A started main instance never exits; spawning must come back after the grace period.
    monkeypatch.setattr(_gromit, "STARTUP_GRACE", 0.2)
    marker = tmp_path / "still-running"
    spawn_gromit([script(tmp_path, f"sleep 0.6; touch {marker}")])
    assert not marker.exists()  # returned before the child finished, without killing it


def test_spawn_with_an_instance_running_exits_cleanly(tmp_path):
    spawn_gromit([script(tmp_path, "exit 0")])


def test_spawn_reports_an_early_failure(tmp_path):
    with pytest.raises(GromitError) as info:
        spawn_gromit([script(tmp_path, "echo 'cannot open display' >&2; exit 1")])
    assert info.value.label == "error"
    assert "cannot open display" in str(info.value)


def test_spawn_missing_binary(tmp_path):
    with pytest.raises(GromitError) as info:
        spawn_gromit([str(tmp_path / "nope")])
    assert info.value.label == "not found"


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
