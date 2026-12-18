# SPDX-License-Identifier: GPL-3.0-or-later
# main.py — StreamController plugin entry point for Gromit-MPX (on-screen annotation).
#
# What / why: Loaded by StreamController when this folder is present in its plugins dir.
# Registers "Pen Preset" (switch Gromit's pen to a stored colour/width/tool, see
# PenPreset.py) and the command keys (Commands.py), which show Gromit's state (_status.py).
# Every key runs the Gromit client binary configured in the plugin settings: `--pen`,
# `--edit` and `--status` need the Gromit-MPX built from this repository, not an upstream
# release. Installed with ../install.sh, not through the StreamController store.
# Created 2026-12-18.
#
# When to change: to register more actions or bump the version here.

import os
import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw
from src.backend.DeckManagement.InputIdentifier import Input
from src.backend.PluginManager.ActionHolder import ActionHolder
from src.backend.PluginManager.ActionInputSupport import ActionInputSupport
from src.backend.PluginManager.PluginBase import PluginBase

# Allow absolute imports of sibling modules regardless of how the plugin is loaded.
sys.path.append(os.path.dirname(__file__))

from ._gromit import fetch_status, run_async
from ._logic import DEFAULT_EXECUTABLE, resolve_executable
from ._status import StatusPoller
from .Commands import COMMAND_ACTIONS
from .PenPreset import PenPreset

# Stream Deck keys only; dials/touchscreens are not meaningful for these actions.
_KEY_ONLY = {
    Input.Key: ActionInputSupport.SUPPORTED,
    Input.Dial: ActionInputSupport.UNSUPPORTED,
    Input.Touchscreen: ActionInputSupport.UNSUPPORTED,
}


class GromitPlugin(PluginBase):
    def __init__(self):
        super().__init__()
        # Identity (_logic.pen_identity) of the pen last selected from the deck; PenPreset
        # keys holding it draw the "active" ring. Session-only.
        self.active_pen: tuple | None = None
        self.has_plugin_settings = True  # the Gromit executable path
        # Gromit's state, shared by all keys (see _status.py).
        self.status = StatusPoller(fetch=lambda: fetch_status(self._executable()), run_async=run_async)

        actions = [("PenPreset", "Pen Preset", PenPreset), *COMMAND_ACTIONS]
        for suffix, name, action in actions:
            self.add_action_holder(
                ActionHolder(
                    plugin_base=self,
                    action_base=action,
                    action_id_suffix=suffix,
                    action_name=name,
                    action_support=_KEY_ONLY,
                )
            )

        self.register(
            plugin_name="Gromit-MPX",
            github_repo="https://github.com/d-krupke/gromit-mpx",
            plugin_version="0.1.0",
            app_version="1.5.0-beta",
        )

    def get_settings_area(self):
        group = Adw.PreferencesGroup(
            title="Gromit-MPX",
            description=(
                "The gromit-mpx binary the keys run. The keys need a build that supports "
                f"--pen, --edit and --status. Leave empty to use “{DEFAULT_EXECUTABLE}” from PATH."
            ),
        )
        row = Adw.EntryRow(title="Executable")
        row.set_text((self.get_settings() or {}).get("executable", ""))
        row.connect("notify::text", lambda entry, _: self._save_executable(entry.get_text()))
        group.add(row)
        return group

    def _executable(self) -> str:
        return resolve_executable((self.get_settings() or {}).get("executable"))

    def _save_executable(self, text: str) -> None:
        settings = self.get_settings() or {}
        settings["executable"] = text.strip()
        self.set_settings(settings)
