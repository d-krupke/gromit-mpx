# SPDX-License-Identifier: GPL-3.0-or-later
# test_client.py — com_dkrupke_GromitMPX/_gromit.run_gromit against real (fake) executables.
#
# Why: the key's error label comes from how the subprocess fails; these run actual child
# processes so a missing binary, a non-zero exit and a hung client are each mapped.

import stat

import pytest

from com_dkrupke_GromitMPX import _gromit
from com_dkrupke_GromitMPX._gromit import GromitError, run_gromit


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
