# nagaiyo

This skill rewrites AI-generated text that feels verbose or hard to read. It cuts redundancy while keeping the core message, facts, code, warnings, and required actions.

## Usage

With no argument, it shortens the previous assistant response at the `medium` level. After the rewritten text, it shows one line that says what was removed.

The rewritten text stands on its own: it does not point at content by a label or pointer alone, such as "Option A" or "the above".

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

| Level | Keeps a sentence if | Removes | Rough length |
| --- | --- | --- | --- |
| `low` | It tells the reader anything | Preambles, restatements, filler, closing recaps and offers | 70-90% |
| `medium` | The reader would notice it was gone | Also duplicated points, extra examples, obvious explanations, generic cautions, decorative structure | 40-70% |
| `high` | The reader would decide or act differently without it | Also reasoning that does not change the decision, options that were ruled out | 20-40% |

See [SKILL.md](SKILL.md) for details.
