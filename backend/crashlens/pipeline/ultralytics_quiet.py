"""Ultralytics sends usage analytics (Google Analytics) from predict/train/val/export when its `sync` setting is on,
which is its default. CrashLens turns that off for its own process only, before any model loads: the in-memory
setting and the already-built events object. Nothing is written to the user's Ultralytics settings file, so other
programs on the machine keep whatever the user chose."""

from __future__ import annotations


def quiet_ultralytics() -> None:
    """Disable Ultralytics analytics in this process. Safe to call more than once."""
    from ultralytics.hub import utils as hub_utils
    from ultralytics.utils import SETTINGS

    dict.__setitem__(SETTINGS, "sync", False)  # bypasses SettingsManager.__setitem__, which would save the file
    hub_utils.events.enabled = False
