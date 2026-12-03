"""PreCompact hook: pass the instructions written by /preparing-compact to compact as its summarization instructions.

The instructions live at .claude/compact-instructions/<session_id>.md.
If the file exists, print it to stdout (Claude Code uses it as the summarization instructions) and delete it afterward.
Otherwise, print nothing and let compact proceed as usual.
"""

import json
import os
import sys
from pathlib import Path


def instructions_dir(hook_data: dict) -> Path | None:
    project_dir = hook_data.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR")
    if not project_dir:
        return None
    return Path(project_dir) / ".claude" / "compact-instructions"


def main() -> int:
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")

    hook_data = json.load(sys.stdin)
    session_id = hook_data.get("session_id")
    if not session_id:
        return 0

    directory = instructions_dir(hook_data)
    if directory is None:
        return 0

    path = directory / f"{session_id}.md"
    if not path.is_file():
        return 0

    sys.stdout.write(path.read_text(encoding="utf-8"))
    path.unlink()
    return 0


if __name__ == "__main__":
    sys.exit(main())
