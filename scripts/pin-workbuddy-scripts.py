#!/usr/bin/env python3
"""Point the WorkBuddy guide at the commit that holds the current WorkBuddy scripts.

Usage: python3 scripts/pin-workbuddy-scripts.py [COMMIT]    (default: HEAD)

Commit the WorkBuddy bootstrap or installer change first, run this, then commit the guide.
A file cannot name the commit that contains it, so the guide always names an earlier
commit. Merge the pull request with a merge commit so that commit stays on main.
"""

from __future__ import annotations

import hashlib
import importlib.util
import re
import sys
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location(
    "check_production_plugin", Path(__file__).with_name("check-production-plugin.py")
)
assert _SPEC is not None and _SPEC.loader is not None
check = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(check)

# The guide line that holds each bootstrap's SHA-256.
BOOTSTRAP_HASH_LINES = {
    "workbuddy-cn-bootstrap-macos.sh": re.compile(r"""(\[ "\$quandora_bootstrap_sha" = ')[0-9a-f]{64}(')"""),
    "workbuddy-cn-bootstrap-windows.ps1": re.compile(r"""(\.Hash -ne ')[0-9a-fA-F]{64}(')"""),
}


def _fail(message: str) -> int:
    print(f"error: {message}", file=sys.stderr)
    return 1


def main(argv: list[str]) -> int:
    if len(argv) > 2:
        print(__doc__, file=sys.stderr)
        return 2
    target = argv[1] if len(argv) == 2 else "HEAD"
    resolved = check._git("rev-parse", "--verify", f"{target}^{{commit}}")
    if resolved.returncode != 0:
        return _fail(f"{target} is not a commit")
    commit = resolved.stdout.decode().strip()

    pinned: dict[str, bytes] = {}
    for bootstrap_name, installer_name, _ in check.WORKBUDDY_PLATFORM_SCRIPTS:
        for name in (bootstrap_name, installer_name):
            content = check._git("show", f"{commit}:plugins/quandora/scripts/{name}")
            if content.returncode != 0 or content.stdout != (check.PLUGIN_ROOT / "scripts" / name).read_bytes():
                return _fail(f"{name} at {commit[:12]} differs from the working tree; commit the script change first")
            pinned[name] = content.stdout

    guide = check.WORKBUDDY_GUIDE.read_text(encoding="utf-8")
    guide, references = check.WORKBUDDY_SCRIPT_REF.subn(
        lambda match: match.group(0).replace(f"/{match.group(1)}/", f"/{commit}/", 1), guide
    )
    if references == 0:
        return _fail("the guide names no WorkBuddy script")
    for name, line in BOOTSTRAP_HASH_LINES.items():
        digest = hashlib.sha256(pinned[name]).hexdigest()
        guide, count = line.subn(lambda match: f"{match.group(1)}{digest}{match.group(2)}", guide)
        if count != 1:
            return _fail(f"the guide has {count} SHA-256 lines for {name}, expected 1")
    check.WORKBUDDY_GUIDE.write_text(guide, encoding="utf-8")
    print(f"Pinned {check.WORKBUDDY_GUIDE.relative_to(check.REPOSITORY_ROOT)} to {commit}.")
    print("Commit the guide, and merge the pull request with a merge commit.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
