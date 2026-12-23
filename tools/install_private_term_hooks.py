#!/usr/bin/env python3
"""Install private-term hooks without discarding existing hooks."""

import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
NAMES = ("pre-commit", "commit-msg", "pre-push")
MARKER = b"# private-terms-hook\n"


def main():
    result = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "--git-path", "hooks"],
        check=True, capture_output=True, text=True,
    )
    hook_dir = Path(result.stdout.strip())
    if not hook_dir.is_absolute():
        hook_dir = ROOT / hook_dir
    hook_dir = hook_dir.resolve()
    if not hook_dir.is_relative_to(ROOT):
        raise ValueError(f"Hooks directory is outside the repository: {hook_dir}")
    hook_dir.mkdir(parents=True, exist_ok=True)
    for name in NAMES:
        hook = hook_dir / name
        previous = hook_dir / f"{name}.previous"
        if hook.is_symlink() or previous.is_symlink():
            raise ValueError(f"Cannot safely install over a symbolic link: {hook}")
        if hook.exists() and MARKER not in hook.read_bytes() and previous.exists():
            raise ValueError(f"Existing hook backup would be overwritten: {previous}")
    for name in NAMES:
        hook = hook_dir / name
        previous = hook_dir / f"{name}.previous"
        template = (ROOT / "git-hooks" / name).read_bytes()
        if hook.exists() and MARKER not in hook.read_bytes():
            hook.rename(previous)
        hook.write_bytes(template)
        os.chmod(hook, 0o755)
        print(f"Installed {hook}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"Hook installation failed: {exc}", file=sys.stderr)
        sys.exit(1)
