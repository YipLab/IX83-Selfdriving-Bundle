#!/usr/bin/env python3
"""Offline checks for the saved snap survey/review/revisit inputs.

This tool never builds a session, starts services, or contacts hardware. Use
the installed Redsun application environment. A passing result is not a live
camera-mode, device, specimen, or physical safety acceptance.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def check_profile(profile: str, path: Path) -> list[str]:
    """Check the selected instrument composition without starting services."""
    import yaml

    expected = {
        "ix71": (("searching-imaging-ix71-asi-pvcam-sapphire",), "asi-serial-stage"),
        "ix83": (("searching-imaging-ix83-ludl-sapphire", "ix83-native-ludl-ascii"), "ludl-legacy-ascii-stage"),
    }
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError) as error:
        return [f"session profile could not be read: {error}"]
    if not isinstance(data, dict):
        return ["session profile must be a YAML mapping"]
    expected_sessions, stage_plugin = expected[profile]
    problems = []
    if data.get("session") not in expected_sessions:
        problems.append(f"expected {profile} session in {expected_sessions!r}")
    services = data.get("services")
    if not isinstance(services, dict):
        return [*problems, "session profile has no services mapping"]
    plugins = {v.get("plugin_id") for v in services.values() if isinstance(v, dict)}
    for plugin in ("mmcore-camera", stage_plugin, "ix83-optics"):
        if plugin not in plugins:
            problems.append(f"session profile is missing service plugin {plugin!r}")
    return problems


def check(calibration: Path, review_config: Path) -> list[str]:
    """Validate both inputs using the acquisition application's own loaders."""
    from redsun_searching_is_imaging.presenter.saved_snap_plans import (
        _load_snap_review_config,
        _read_hand_eye_calibration,
    )

    problems: list[str] = []
    try:
        _read_hand_eye_calibration(calibration)
    except (OSError, ValueError, TypeError, KeyError) as error:
        problems.append(f"calibration rejected: {error}")
    try:
        config = _load_snap_review_config(review_config)
        value = config.values["calibration_record"]
        referenced = Path(value)
        if not referenced.is_absolute():
            referenced = review_config.parent / referenced
        if referenced.resolve() != calibration.resolve():
            problems.append("review configuration references a different calibration")
        specimen = config.values["specimen_id"]
        if specimen.strip().upper().startswith("REPLACE-"):
            problems.append("review specimen_id is a template placeholder")
    except (OSError, ValueError, TypeError, KeyError) as error:
        problems.append(f"review configuration rejected: {error}")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("ix71", "ix83"), required=True)
    parser.add_argument("--session-config", type=Path, required=True)
    parser.add_argument("--calibration", type=Path, required=True)
    parser.add_argument("--review-config", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        problems = check_profile(args.profile, args.session_config)
        problems.extend(check(args.calibration, args.review_config))
    except ImportError as error:
        print(f"Cannot load Redsun validators: {error}", file=sys.stderr)
        print("Run with the installed Redsun app environment.", file=sys.stderr)
        return 2
    for problem in problems:
        print(f"REFUSED: {problem}")
    print("NOT CHECKED: device/session availability, live mode match, physical safety, "
          "specimen and downstream artifacts")
    if problems:
        return 1
    print(f"PASS: {args.profile} profile identifiers and saved inputs passed offline checks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
