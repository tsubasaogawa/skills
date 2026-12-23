import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1]


class PrivateTermHooksTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.env = os.environ.copy()
        self.env.update({"HOME": str(self.root), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"})
        self.run_git("init", "-q")
        self.run_git("config", "user.name", "Example User")
        self.run_git("config", "user.email", "user@example.invalid")
        self.run_git("config", "commit.gpgsign", "false")
        shutil.copytree(SOURCE / "tools", self.repo / "tools", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(SOURCE / "git-hooks", self.repo / "git-hooks")
        self.rules = self.root / "rules.txt"
        self.rules.write_text("NEVER_SHARE_WORD\n")
        self.run_git("config", "--add", "privateTerms.patternFile", str(self.rules))
        (self.repo / "content.txt").write_text("safe\n")
        self.run_git("add", "content.txt")
        self.run_git("commit", "-qm", "initial")

    def run_git(self, *args, check=True):
        return subprocess.run(["git", *args], cwd=self.repo, env=self.env, capture_output=True, text=True, check=check)

    def install(self, check=True):
        return subprocess.run(["python3", "tools/install_private_term_hooks.py"], cwd=self.repo, env=self.env, capture_output=True, text=True, check=check)

    def commit_content(self, text, message, *options):
        (self.repo / "content.txt").write_text(text)
        self.run_git("add", "content.txt")
        return self.run_git("commit", "-qm", message, *options, check=False)

    def test_staged_full_file_and_commit_message_are_checked(self):
        self.install()
        result = self.commit_content("NEVER_SHARE_WORD\n", "safe")
        self.assertNotEqual(result.returncode, 0)
        result = self.commit_content("safe update\n", "NEVER_SHARE_WORD")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("commit message", result.stderr)
        result = self.commit_content("NEVER_SHARE_WORD\n", "bypass", "--no-verify")
        self.assertEqual(result.returncode, 0, result.stderr)
        result = self.commit_content("NEVER_SHARE_WORD\nnew safe line\n", "safe")
        self.assertNotEqual(result.returncode, 0)

    def test_missing_and_invalid_rules_block_commits(self):
        self.install()
        self.rules.unlink()
        result = self.commit_content("safe update\n", "safe")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Cannot load rules", result.stderr)
        self.rules.write_text("[\n")
        result = self.run_git("commit", "-qm", "safe", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Invalid regular expression", result.stderr)

    def test_multiple_rule_files_include_json_rules(self):
        json_rules = self.root / "extra.json"
        json_rules.write_text('{"patterns": ["ANOTHER_PRIVATE_WORD"]}')
        self.run_git("config", "--add", "privateTerms.patternFile", str(json_rules))
        self.install()
        result = self.commit_content("ANOTHER_PRIVATE_WORD\n", "safe")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("file: content.txt", result.stderr)

    def test_annotated_tag_message_is_checked(self):
        self.install()
        self.run_git("tag", "-a", "safe-tag", "-m", "NEVER_SHARE_WORD")
        remote = self.root / "remote.git"
        subprocess.run(["git", "init", "--bare", "-q", str(remote)], env=self.env, check=True)
        result = self.run_git("push", str(remote), "refs/tags/safe-tag", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("tag:", result.stderr)

    def test_ignored_file_forced_into_index_is_blocked(self):
        self.install()
        (self.repo / ".gitignore").write_text("local.txt\n")
        (self.repo / "local.txt").write_text("safe\n")
        self.run_git("add", "-f", "local.txt")
        result = self.run_git("commit", "-qm", "safe", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ignored file staged", result.stderr)

    def test_push_checks_intermediate_commits(self):
        self.install()
        self.assertEqual(self.commit_content("NEVER_SHARE_WORD\n", "secret", "--no-verify").returncode, 0)
        self.assertEqual(self.commit_content("safe again\n", "remove").returncode, 0)
        remote = self.root / "remote.git"
        subprocess.run(["git", "init", "--bare", "-q", str(remote)], env=self.env, check=True)
        result = self.run_git("push", str(remote), "HEAD:refs/heads/safe-branch", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Private term found", result.stderr)

    def test_push_checks_commit_metadata_and_branch_names(self):
        self.install()
        self.assertEqual(self.commit_content("updated\n", "NEVER_SHARE_WORD", "--no-verify").returncode, 0)
        remote = self.root / "remote.git"
        subprocess.run(["git", "init", "--bare", "-q", str(remote)], env=self.env, check=True)
        result = self.run_git("push", str(remote), "HEAD:refs/heads/NEVER_SHARE_WORD", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("remote ref", result.stderr)
        self.assertIn("commit:", result.stderr)

    def test_hashes_are_not_treated_as_commit_text(self):
        tree = self.run_git("rev-parse", "HEAD^{tree}").stdout.strip()
        self.rules.write_text(tree + "\n")
        self.install()
        remote = self.root / "remote.git"
        subprocess.run(["git", "init", "--bare", "-q", str(remote)], env=self.env, check=True)
        result = self.run_git("push", str(remote), "HEAD:refs/heads/safe-branch", check=False)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_installer_preserves_existing_hooks_and_push_input(self):
        hooks = self.repo / ".git" / "hooks"
        (hooks / "pre-commit").write_text("#!/bin/sh\nprintf called > legacy-commit\n")
        (hooks / "pre-commit").chmod(0o755)
        (hooks / "pre-push").write_text("#!/bin/sh\ncat > legacy-push-input\n")
        (hooks / "pre-push").chmod(0o755)
        self.install()
        self.install()
        self.assertEqual(self.commit_content("safe update\n", "safe").returncode, 0)
        self.assertEqual((self.repo / "legacy-commit").read_text(), "called")
        remote = self.root / "remote.git"
        subprocess.run(["git", "init", "--bare", "-q", str(remote)], env=self.env, check=True)
        result = self.run_git("push", str(remote), "HEAD:refs/heads/safe-branch", check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("refs/heads/safe-branch", (self.repo / "legacy-push-input").read_text())

    def test_installer_refuses_to_overwrite_an_existing_backup(self):
        hooks = self.repo / ".git" / "hooks"
        (hooks / "pre-commit").write_text("existing")
        (hooks / "pre-commit.previous").write_text("backup")
        result = self.install(check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((hooks / "pre-commit").read_text(), "existing")
        self.assertEqual((hooks / "pre-commit.previous").read_text(), "backup")


if __name__ == "__main__":
    unittest.main()
