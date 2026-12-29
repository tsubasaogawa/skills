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

Each level is one question, asked of every unit of the original: a sentence, a list item, a table row, a code block. A unit stays only if the answer is yes.

| Level | The question | What usually fails it | Rough length |
| --- | --- | --- | --- |
| `low` | Does it tell the reader anything? | Wording, not content: preambles, restating the question, narration of what you did or are about to do, closing recaps, offers of further help, filler phrases, empty hedges, decorative emphasis | 70-90% |
| `medium` | Would the reader notice if it were gone? | Also: a point already made elsewhere, examples after the first, background the reader already has, explanations of the obvious, cautions that would fit any situation, how the answer was found, headings and bullets that do not carry structure | 40-70% |
| `high` | Would the reader decide or act differently without it? | Also: reasoning that does not change the decision, options that were ruled out (unless the reader is asked to choose among them), detail the reader can get by asking | 20-40% |

The length is the rewrite's character count against the original's. Use it to check your work, not as a goal:

- Longer than the range: something that fails the question is still there. Ask the question again of each remaining unit, and tighten the wording.
- Still longer because of must-keep items: leave it. Never cut a must-keep item to reach the range.
- Shorter than the range: check that you did not drop a unit that passes the question.

If the text is already as short as the level allows, say so in one line and stop instead of rewriting.

## Must keep at every level

- The core message: the answer, conclusion, or decision the text exists to deliver
- Facts, numbers, dates, proper nouns, identifiers, file paths, URLs, commands, and error messages, written exactly as in the original. A fact may go when its whole unit fails the level's question; it may not be altered or rounded
- Code blocks, unchanged. At `high`, a code block may go only if it duplicates another one
- Warnings, caveats, and preconditions that change what the reader does. A caution that applies to this situation stays; one that would fit any situation ("be careful in production") is padding
- Actions the reader must take, and questions the reader has to answer before the work can go on. An open offer of more help is not such a question
- The level of certainty. Do not turn "probably" into a statement of fact, or the other way around

## The rewrite must stand on its own

The rewrite replaces the original. The reader should not have to look back at the original, or remember the earlier conversation, to understand it.

Shortening makes it tempting to point at content instead of stating it. That saves a few words and costs the reader more: they have to recall, or go and find, what the pointer meant. So:

- Do not refer to anything by a label, a number, or a pointer alone: "Option A", "the second approach", "item 3", "the above", "as mentioned", "the former" (案 A, 2 点目, 上記, 前述のとおり, 前者). Say what it is: "raising the timeout to 120 seconds", not "Option A"
- If the reader needs the label itself, for example to answer with it, keep the label and put the content next to it every time the reader decides or acts on it: "Option A (raise the timeout to 120 seconds)". Defining it once further up is not enough
- When you cut the passage that introduced a term, label, or abbreviation, do not leave later uses of it hanging. Restate it briefly or reword
- If the original itself points by label at something, in its own text or in the earlier conversation, and you know what it refers to, write the content in. This adds words but no information, so it does not count as adding to the original

This section outranks the length ranges.

## How to rewrite

1. Before writing, work out the core message in one sentence, list the must-keep items, and decide what the reader will do with the text: choose, carry out steps, or only be informed. Keep this to yourself.
2. Ask the level's question of every unit of the original and collect the units that pass.
3. Write a new text from those units. Do not trim the original in place: that keeps its skeleton (the headings, the order, one paragraph per point), and the skeleton is often where the length is. Put the core message first, then what the reader has to do or answer, then the support that passed.
4. Tighten the wording:
   - Say each thing once
   - Drop words that announce content instead of delivering it ("It is worth noting that", 「〜という点についてですが」)
   - Prefer the direct form ("in order to" → "to", 「〜することができます」→「〜できます」)
   - Merge sentences that share a subject
   - When several items are compared on the same attributes, a table is often shorter than prose
5. Keep the original's language, register, and tone (polite or plain form, dialect, persona). Do not add new information, opinions, or emphasis.
6. Keep Markdown only where structure helps reading: steps in order, parallel items, tables of comparable values. Turn short lists of two or three items into a sentence when that reads better.
7. Check the result three ways: every must-keep item is there, it reads on its own without labels or pointers, and the length fits the level.

## Example

Original:

> Great question! Let me walk you through what I found. I looked at the deploy logs and the load balancer settings. There are basically two ways to fix this. Option A is to raise the idle timeout from 60 to 120 seconds, which is a one-line change. Option B is to make the export job asynchronous, which removes the limit entirely but takes about three days of work. The 504 errors happen because the export endpoint takes around 90 seconds, which is longer than the 60-second idle timeout. I'd recommend Option A for now since it's quick. Note that Option A will stop helping if exports grow past 120 seconds. As always, test changes in staging first. Let me know if you have any other questions!

`low`:

> The 504 errors happen because the export endpoint takes around 90 seconds, longer than the 60-second idle timeout. There are two ways to fix this. One is to raise the idle timeout from 60 to 120 seconds, a one-line change. The other is to make the export job asynchronous, which removes the limit entirely but takes about three days of work. I'd recommend raising the timeout for now since it's quick. It will stop helping if exports grow past 120 seconds. Test changes in staging first.
>
> ---
>
> Removed: greeting, narration of the investigation, closing offer

`medium`:

> The 504 errors happen because the export endpoint takes around 90 seconds, longer than the 60-second idle timeout. I'd recommend raising the idle timeout to 120 seconds for now, a one-line change. It will stop helping if exports grow past 120 seconds; making the export job asynchronous removes the limit but takes about three days.
>
> ---
>
> Removed: greeting, how the cause was found, the staging reminder

`high`:

> I'd recommend raising the idle timeout from 60 to 120 seconds: the export endpoint takes around 90 seconds, which causes the 504 errors. It will stop helping if exports grow past 120 seconds.
>
> ---
>
> Removed: the asynchronous-export option (about three days of work), how the cause was found

## Output

- Output the rewritten text first, with no preface such as "Here is the shorter version".
- After it, add a horizontal rule (`---`) and one line that says what was removed, in the user's language: a short label and the kinds of content, separated by commas (`Removed: ...`, `削ったもの: ...`).
  - It exists so the reader can ask for something back. Name a dropped topic specifically ("the asynchronous-export option"), and lump wording-level cuts into a word or two ("greeting, filler")
  - One line only: no bullets, no quotes of removed passages, no list of what was kept, no word counts
- When you stop because the text is already short enough, do not add that line.
- For a file target, show the rewritten text in the chat and do not modify the file. Overwrite it only if the user asks for that in a later message.
