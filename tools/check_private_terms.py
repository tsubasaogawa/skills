#!/usr/bin/env python3
"""Check Git changes against private, locally configured regular expressions."""

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OBJECT_ID = re.compile(r"^[0-9a-f]{40}([0-9a-f]{24})?$")


class CheckError(Exception):
    pass


def command(*args, input=None):
    return subprocess.run(args, input=input, stdout=subprocess.PIPE, stderr=subprocess.PIPE)


def git(*args, input=None):
    result = command("git", "-C", str(ROOT), *args, input=input)
    if result.returncode:
        raise CheckError(f"Git command failed: {args[0]}")
    return result.stdout


def load_patterns():
    result = command("git", "-C", str(ROOT), "config", "--get-all", "privateTerms.patternFile")
    if result.returncode not in (0, 1):
        raise CheckError("Cannot read privateTerms.patternFile configuration")
    paths = result.stdout.decode("utf-8", "strict").splitlines()
    if not paths:
        paths = ["~/.config/git/sensitive-patterns"]
    entries = []
    for name in paths:
        path = Path(name).expanduser()
        if not path.is_absolute():
            path = ROOT / path
        try:
            text = path.read_text(encoding="utf-8")
            if path.suffix == ".json":
                values = json.loads(text)["patterns"]
                if not isinstance(values, list):
                    raise ValueError("patterns must be a list")
            else:
                values = [line for line in text.splitlines() if line.strip() and not line.startswith("#")]
            if not values or any(not isinstance(value, str) or not value.strip() for value in values):
                raise ValueError("patterns must be non-empty strings")
            entries.extend(values)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise CheckError(f"Cannot load rules from {path}: {exc}") from exc
    compiled = []
    for entry in dict.fromkeys(entries):
        try:
            pattern = re.compile(entry)
        except re.error as exc:
            raise CheckError(f"Invalid regular expression: {exc}") from exc
        if pattern.search(""):
            raise CheckError("A rule matches empty text")
        compiled.append(pattern)
    return compiled


class Scanner:
    def __init__(self, patterns):
        self.patterns = patterns
        self.blobs = {}
        self.findings = set()

    def matches(self, data):
        text = data.decode("utf-8", "replace")
        lines = text.splitlines()
        return any(pattern.search(text) or any(pattern.search(line) for line in lines) for pattern in self.patterns)

    def check(self, data, location):
        if self.matches(data):
            self.findings.add(location)

    def blob(self, oid, path):
        if oid not in self.blobs:
            self.blobs[oid] = self.matches(git("cat-file", "blob", oid))
        if self.blobs[oid]:
            self.findings.add(f"file: {path}")

    def tree(self, revision):
        for entry in filter(None, git("ls-tree", "-r", "-z", revision).split(b"\0")):
            metadata, name = entry.split(b"\t", 1)
            mode, kind, oid = metadata.decode("ascii").split()
            path = name.decode("utf-8", "replace")
            self.check(name, f"path: {path}")
            if mode == "160000":
                raise CheckError(f"Cannot inspect submodule: {path}")
            if kind == "blob":
                self.blob(oid, path)

    def report(self):
        for location in sorted(self.findings):
            print(f"Private term found in {location}", file=sys.stderr)
        return 1 if self.findings else 0


def check_staged(scanner):
    names = list(filter(None, git("diff", "--cached", "--name-only", "--diff-filter=ACMRT", "--no-renames", "-z").split(b"\0")))
    if names:
        result = command("git", "-C", str(ROOT), "check-ignore", "--no-index", "-z", "--stdin", input=b"\0".join(names) + b"\0")
        if result.returncode not in (0, 1):
            raise CheckError("Cannot inspect ignored paths")
        for name in filter(None, result.stdout.split(b"\0")):
            scanner.findings.add(f"ignored file staged: {name.decode('utf-8', 'replace')}")
    indexed = {}
    for entry in filter(None, git("ls-files", "--stage", "-z").split(b"\0")):
        metadata, name = entry.split(b"\t", 1)
        indexed.setdefault(name, []).append(metadata)
    for name in names:
        path = name.decode("utf-8", "replace")
        scanner.check(name, f"path: {path}")
        if name not in indexed:
            raise CheckError(f"Cannot inspect staged file: {path}")
        for metadata in indexed[name]:
            mode, oid, stage = metadata.decode("ascii").split()
            if stage != "0" or mode == "160000":
                raise CheckError(f"Cannot inspect unmerged file or submodule: {path}")
            scanner.blob(oid, path)
    scanner.check(git("var", "GIT_AUTHOR_IDENT"), "commit author")
    scanner.check(git("var", "GIT_COMMITTER_IDENT"), "commit committer")


def check_commit(scanner, oid):
    headers, _, message = git("cat-file", "commit", oid).partition(b"\n\n")
    metadata = b"\n".join(line for line in headers.splitlines() if line.startswith((b"author ", b"committer ", b"encoding ")))
    scanner.check(metadata + b"\n" + message, f"commit: {oid[:12]}")
    scanner.tree(oid)


def check_tag(scanner, oid):
    tag = git("cat-file", "tag", oid)
    headers, _, message = tag.partition(b"\n\n")
    metadata = b"\n".join(line for line in headers.splitlines() if line.startswith((b"tag ", b"tagger ")))
    scanner.check(metadata + b"\n" + message, f"tag: {oid[:12]}")
    target = headers.split(b"\n", 1)[0].removeprefix(b"object ").decode("ascii")
    if not OBJECT_ID.fullmatch(target):
        raise CheckError("Invalid annotated tag")
    return target


def check_push(scanner, data):
    checked = set()
    for line in data.decode("utf-8", "strict").splitlines():
        fields = line.split(" ")
        if len(fields) != 4:
            raise CheckError("Invalid pre-push input")
        local_ref, local_oid, remote_ref, remote_oid = fields
        if not OBJECT_ID.fullmatch(local_oid) or not OBJECT_ID.fullmatch(remote_oid):
            raise CheckError("Invalid object ID in pre-push input")
        if not int(local_oid, 16):
            continue
        scanner.check(local_ref.encode(), f"local ref: {local_ref}")
        scanner.check(remote_ref.encode(), f"remote ref: {remote_ref}")
        oid = local_oid
        kind = git("cat-file", "-t", oid).decode().strip()
        while kind == "tag":
            oid = check_tag(scanner, oid)
            kind = git("cat-file", "-t", oid).decode().strip()
        if kind == "blob":
            scanner.blob(oid, local_ref)
            continue
        if kind == "tree":
            scanner.tree(oid)
            continue
        if kind != "commit":
            raise CheckError(f"Unsupported Git object: {kind}")
        args = ["rev-list", oid]
        if int(remote_oid, 16) and command("git", "-C", str(ROOT), "cat-file", "-e", remote_oid).returncode == 0:
            args.append("^" + remote_oid)
        for commit in git(*args).decode("ascii").splitlines():
            if commit not in checked:
                checked.add(commit)
                check_commit(scanner, commit)


def main():
    try:
        scanner = Scanner(load_patterns())
        if len(sys.argv) == 2 and sys.argv[1] == "staged":
            check_staged(scanner)
        elif len(sys.argv) == 3 and sys.argv[1] == "message":
            scanner.check(Path(sys.argv[2]).read_bytes(), "commit message")
        elif len(sys.argv) == 2 and sys.argv[1] == "push":
            check_push(scanner, sys.stdin.buffer.read())
        else:
            raise CheckError("Invalid arguments")
        return scanner.report()
    except (CheckError, OSError, UnicodeError, ValueError) as exc:
        print(f"Private-term check failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
