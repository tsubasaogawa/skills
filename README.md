# skills

A collection of personal skills. Each directory is a self-contained skill; its `SKILL.md` defines the trigger conditions and workflow.

## Skills

| Skill | Description |
| --- | --- |
| [ai-credit-efficient-review](ai-credit-efficient-review/) | Review efficiently by focusing AI Credit on material risks |
| [branch-tldr](branch-tldr/) | Summarize a branch or PR's committed changes in three points |
| [drafting-tweet-from-today](drafting-tweet-from-today/) | List today's session insights, let the user choose a theme, and draft a 140-character-or-less X post |
| [finding-unused-customizations](finding-unused-customizations/) | List custom skills and subagents unused in recent Claude Code sessions (Claude Code only) |
| [hacker-news-digest](hacker-news-digest/) | Create a Japanese digest of yesterday's popular Hacker News stories |
| [japanese-tech-writing](japanese-tech-writing/) | Create and revise natural, clear Japanese technical writing |
| [nagaiyo](nagaiyo/) | Shorten verbose AI-generated text at a chosen level without losing the core message |
| [natural-japanese](natural-japanese/) | Write, revise, and score natural Japanese documents (fork of coji/natural-japanese) |
| [pr-branch-composition-check](pr-branch-composition-check/) | Verify that a PR contains commits only from specified branches or PRs |
| [preparing-compact](preparing-compact/) | Prepare summarization instructions for the next task before `/compact` |
| [prompt-feedback](prompt-feedback/) | Provide good / more / next action feedback on conversation prompts |
| [resume-improver](resume-improver/) | Restructure Japanese resumes while preserving supporting evidence |
| [semantic-commit-helper](semantic-commit-helper/) | Create a Conventional Commits message and commit staged changes |
| [session-stocker](session-stocker/) | Save a conversation as a Markdown note in an artifacts directory |
| [syncing-forked-skills](syncing-forked-skills/) | Interactively apply upstream updates to a customized forked skill |
| [tf-destroy-plan-inverter](tf-destroy-plan-inverter/) | Desk-check a Terraform destroy diff as an equivalent create plan |

## Installation

Install a single skill in the current repository:

```console
gh skill install tsubasaogawa/skills branch-tldr
npx skills add tsubasaogawa/skills --skill branch-tldr
```

Install every skill:

```console
gh skill install tsubasaogawa/skills --all
npx skills add tsubasaogawa/skills --all
```

The default installation scope is `project`. Add `--scope user` to make a skill available across your local projects:

```console
gh skill install tsubasaogawa/skills branch-tldr --agent github-copilot --scope user
```

## Usage

Skills activate when a request matches the description in their `SKILL.md`, for example:

```text
Summarize this branch's changes in three lines.
Commit my staged changes.
Convert this destroy plan into an equivalent create plan.
```

See each skill's `README.md` for its arguments, configuration, and examples.

## Private-term checks

Contributors can check for terms that should not be published using the Git hooks in `git-hooks/`.
The checks require Python 3.9 or later and read private regular expressions from local files;
do not commit those files. By default, the checks use `~/.config/git/sensitive-patterns`, with one
Python regular expression per line. Empty lines and lines starting with `#` are ignored.

To use other rule files, configure one or more paths in the local Git configuration:

```console
git config --local --add privateTerms.patternFile /path/to/patterns.txt
git config --local --add privateTerms.patternFile /path/to/patterns.json
python3 tools/install_private_term_hooks.py
```

JSON files must contain an object with a non-empty `patterns` array of regular expressions. Once
configured, the listed files replace the default path. Missing, empty, or invalid rule files block
commits and pushes. The installer preserves existing hooks as `*.previous` and runs them after the
new checks; it refuses to overwrite an existing backup.

The hooks check staged file names and contents, commit authors and messages, and the refs and
commits being pushed, including intermediate commits and annotated tags. Forcibly staged ignored
files and submodules are rejected. A new branch is checked from its beginning. A push whose remote
tip is unavailable locally is checked without excluding older commits.

These checks only cover configured patterns and decode content as UTF-8. They cannot inspect
encrypted data or reliably inspect binary formats, and they do not cover GitHub web edits, PR or
Issue text, or commands that bypass Git hooks. Review changes before publishing them.
