---
name: nagaiyo
description: Rewrite AI-generated text that the user finds verbose or hard to read, cutting redundancy without losing the core message. Takes a compression level (low, medium, high; default medium). The target is the previous assistant response by default, or text / a file path given as an argument. Run as /nagaiyo when an answer feels too long. Not for summarizing someone else's document, translating, or fixing factual errors.
disable-model-invocation: true
argument-hint: "[low|medium|high] [<text> | <file path>]"
---

# nagaiyo

The user felt that a piece of AI-generated text was too long or hard to read. Rewrite it so a human can read it quickly, keeping the core message and everything the reader needs to act on it.

## Arguments

`$ARGUMENTS` takes the form `[low|medium|high] [<text> | <file path>]`.

1. If the first word is `low`, `medium`, or `high` (case-insensitive), take it as the level and remove it. Otherwise the level is `medium`.
2. The rest decides the target:
   - Empty: your own previous response in this conversation. If there is none, say so in one line and stop.
   - A path to an existing file: the content of that file.
   - Anything else: the text itself.

## Levels

Each level includes everything the levels below it remove.

| Level | What to remove | Rough length |
| --- | --- | --- |
| `low` | Padding only: preambles, restating the question, narration of what you are about to do, closing lines that repeat earlier content, filler phrases, empty hedges, decorative emphasis | 70-90% |
| `medium` | Duplicated points (merge them), extra examples when one is enough, background the reader already has, explanations of the obvious, headings and bullets that do not carry structure, long sentences (split or shorten) | 40-70% |
| `high` | Everything except the conclusion and what the reader needs to act on it: reasoning stays only as far as it changes the reader's decision, alternatives that were not chosen go unless the reader must pick one | 20-40% |

The lengths are guides, not targets. Never cut a must-keep item to reach them. If the text is already as short as the level allows, say so in one line and stop instead of rewriting.

## Must keep at every level

- The core message: the answer, conclusion, or decision the text exists to deliver
- Facts, numbers, dates, proper nouns, identifiers, file paths, URLs, commands, and error messages, written exactly as in the original
- Code blocks, unchanged. At `high`, a code block may go only if it duplicates another one
- Warnings, caveats, and preconditions that change what the reader does
- Actions the reader must take, and questions the original asks the reader
- The level of certainty. Do not turn "probably" into a statement of fact, or the other way around

## How to rewrite

1. Before writing, identify the core message in one sentence and list the must-keep items. Keep both to yourself.
2. Put the core message first. If the original buries it, move it up.
3. Remove what the level allows, then rewrite what remains in short, plain sentences.
4. Keep the original's language, register, and tone (polite or plain form, dialect, persona). Do not add new information, opinions, or emphasis.
5. Keep Markdown only where structure helps reading: steps in order, parallel items, tables of comparable values. Turn short lists of two or three items into a sentence when that reads better.
6. Check the result against the must-keep list. If anything is missing, put it back.

## Output

- Output the rewritten text first, with no preface such as "Here is the shorter version".
- After it, add a horizontal rule (`---`) and a short summary of what was removed:
  - One bullet per kind of removal (for example: preamble, duplicated point, extra example, background), saying briefly what was cut. Up to five bullets; merge minor ones
  - Write it in the user's language
  - Do not quote the removed passages in full, and do not list what was kept or give word counts
  - Keep the summary shorter than the rewritten text. It must not bring back the length the rewrite removed
- When you stop because the text is already short enough, do not add the summary.
- For a file target, show the rewritten text in the chat and do not modify the file. Overwrite it only if the user asks for that in a later message.
