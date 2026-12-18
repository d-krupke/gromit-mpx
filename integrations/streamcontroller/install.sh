#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# install.sh — link (or copy) the com_dkrupke_GromitMPX plugin into StreamController.
#
# What / why: The plugin is not in the StreamController store; it is loaded purely by being
# present in StreamController's plugins directory. This script symlinks the in-repo folder
# into place so edits are picked up on the next StreamController restart. Pass --copy to
# install a detached copy instead of a symlink.
#
# Usage:
#   ./install.sh            # symlink into the default data dir
#   ./install.sh --copy     # copy instead of symlink
#   STREAMCONTROLLER_DATA=/custom/data ./install.sh
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/com_dkrupke_GromitMPX"
DATA_DIR="${STREAMCONTROLLER_DATA:-$HOME/.var/app/com.core447.StreamController/data}"
PLUGINS_DIR="$DATA_DIR/plugins"
DEST="$PLUGINS_DIR/com_dkrupke_GromitMPX"

if [[ ! -d "$PLUGINS_DIR" ]]; then
    echo "error: StreamController plugins dir not found: $PLUGINS_DIR" >&2
    echo "       Set STREAMCONTROLLER_DATA to your data directory and retry." >&2
    exit 1
fi

if [[ -e "$DEST" || -L "$DEST" ]]; then
    echo "removing existing: $DEST"
    rm -rf "$DEST"
fi

if [[ "${1:-}" == "--copy" ]]; then
    cp -r "$SRC" "$DEST"
    echo "copied plugin -> $DEST"
else
    ln -s "$SRC" "$DEST"
    echo "linked plugin -> $DEST -> $SRC"
fi

echo "Done. Restart StreamController to load the plugin."
