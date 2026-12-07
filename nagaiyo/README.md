# nagaiyo

This skill rewrites AI-generated text that feels verbose or hard to read. It cuts redundancy while keeping the core message, facts, code, warnings, and required actions.

## Usage

With no argument, it shortens the previous assistant response at the `medium` level. After the rewritten text, it shows a short summary of what was removed.

```text
/nagaiyo
```

Choose the compression level with `low`, `medium`, or `high`.

```text
/nagaiyo low
/nagaiyo high
```

You can also pass text or a file path. For a file, the result is shown in the chat and the file is not modified.

```text
/nagaiyo high docs/design.md
```

## Levels

| Level | Removes | Rough length |
| --- | --- | --- |
| `low` | Preambles, restatements, filler, closing summaries | 70-90% |
| `medium` | Also duplicated points, extra examples, obvious explanations, decorative structure | 40-70% |
| `high` | Everything except the conclusion and what the reader needs to act on it | 20-40% |

See [SKILL.md](SKILL.md) for details.
