"""finish.py — 直し終えた文書の検査を 1 回で行う。`lint.py --finish` から呼ばれる。

検査を別々のコマンドにしておくと、途中のものが省かれる。まとめて実行し、見る必要のある行だけを短く出す。
判断はしない。直すか残すかは、出力を見たエージェントが決める。

記録ファイル(--phrases)は 1 行に 1 件で書く。直さないと決めたものは、矢印の右を「残す」で始める。
    L12: 「設定ファイルが育っていく」 → 設定ファイルに項目が増えていく
    L30: 「キャッシュが効く」 → 残す(技術の言い方として定着している)

LINE_LIMIT は references/tech-writing-norms.md「整形」の値にそろえる。
"""

from __future__ import annotations

import re
from pathlib import Path

import lint
from calques import find_candidates
from newfacts import locate, new_items
from paragraphs import split_units

LINE_LIMIT = 220
MAX_ROWS = 30

_RECORD_RE = re.compile(r"^\s*(?:[-*]\s*)?L?\d+\s*[:\uFF1A]\s*(.+?)\s*(?:→|->)\s*(.*)$")
_FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
_JA = r"\u3041-\u3096\u30A1-\u30FA\u30FC\u3400-\u4DBF\u4E00-\u9FFF\uF900-\uFAFF"
_FORMAT_RULES = [
    ("全角の丸括弧", re.compile(r"[\uFF08\uFF09]")),
    ("ダッシュ", re.compile(r"[\u2014\u2015]")),
    ("中黒", re.compile(r"\u30FB")),
    ("絵文字", re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")),
    ("半角スペースなし", re.compile(rf"[{_JA}][A-Za-z0-9]|[A-Za-z0-9][{_JA}]")),
]
_NOTATION_EXEMPT_RE = re.compile(r"`[^`]*`|(?<=\])\([^)]*\)|\[\[[^\]|]*|https?://\S+")


def _squeeze(s: str) -> str:
    return re.sub(r"\s+", "", s)


def _contains(text: str, phrase: str) -> bool:
    """「〜」や「…」で省いて書いた言い回しは、残りの部分がすべてあれば含むとみなす。"""
    parts = [p for p in re.split(r"[\u301C\uFF5E~…]+", _squeeze(phrase)) if p]
    return bool(parts) and all(p in text for p in parts)


def check_phrases(record: str, original: str, revised: str) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {"fixed": [], "kept": [], "remaining": [], "not_found": []}
    orig, rev = _squeeze(original), _squeeze(revised)
    for line in filter(str.strip, record.split("\n")):
        m = _RECORD_RE.match(line)
        phrase = re.sub(r"^「(.*)」$", r"\1", m.group(1)) if m else ""
        if not _contains(orig, phrase):
            key = "not_found"
        elif m.group(2).startswith("残す"):
            key = "kept"
        else:
            key = "remaining" if _contains(rev, phrase) else "fixed"
        out[key].append(line.strip())
    return out


def check_format(text: str) -> list[tuple[int, str, str]]:
    out = []
    fence = None
    in_front = False
    for no, line in enumerate(text.split("\n"), start=1):
        if no == 1 and line.strip() == "---":
            in_front = True
            continue
        if in_front:
            in_front = line.strip() != "---"
            continue
        m = _FENCE_RE.match(line)
        if m:
            mark = m.group(1)[0]
            if fence is None:
                fence = mark
            elif fence == mark:
                fence = None
            continue
        if fence is not None:
            continue
        body = _NOTATION_EXEMPT_RE.sub(" ", line)
        for name, rule in _FORMAT_RULES:
            hit = rule.search(body)
            if hit:
                out.append((no, name, body[max(0, hit.start() - 12) : hit.end() + 12].strip()))
        if len(line) > LINE_LIMIT and "://" not in line and not line.lstrip().startswith(("|", ">")):
            out.append((no, f"1 行 {LINE_LIMIT} 文字超", f"{len(line)} 文字"))
    return out


def _print_rows(rows: list[str]) -> None:
    for r in rows[:MAX_ROWS]:
        print(f"  {r}")
    if len(rows) > MAX_ROWS:
        print(f"  ほか {len(rows) - MAX_ROWS} 件。上の行を直してからもう一度実行すると出る")


def run(path: Path, text: str, original: str | None, record: str | None, genre: str | None) -> None:
    summary = []
    print(f"=== 仕上げの検査: {path} ===")

    if original is not None:
        if original == text:
            print("注意: 元の文書と直した文書が同じ内容。直す前に写しを取ったかを確かめる")
        print(f"\n[段落ごとの確認] 元の文書は {len(split_units(original))} 段落")
        if record is None:
            print("  記録なし。SKILL.md §3 の段落ごとの確認を行い、記録ファイルを --phrases に渡す")
            summary.append("段落ごとの確認 未実施")
        else:
            res = check_phrases(record, original, text)
            print(f"  直した {len(res['fixed'])}、残す {len(res['kept'])}、未対応 {len(res['remaining'])}")
            _print_rows([f"未対応: {x}" for x in res["remaining"]])
            _print_rows([f"元の文書に見つからない(書き写しと書式を確かめる): {x}" for x in res["not_found"]])
            summary.append(f"段落ごとの確認 未対応 {len(res['remaining'])}")

    findings = lint.run_lint(text, genre=genre)[0] + lint.run_reading_load(text, genre=genre)[0]
    if original is not None:
        before = lint.run_lint(original, genre=genre)[0] + lint.run_reading_load(original, genre=genre)[0]
        lint.compute_baseline_diff(findings, {"findings": [f.to_dict() for f in before]})
    findings.sort(key=lambda f: (f.status == "persisting", f.line))
    old = sum(f.status == "persisting" for f in findings)
    print(f"\n[lint] 新しい指摘 {len(findings) - old}、元の文書から残っている指摘 {old}")
    _print_rows([
        f"{'残り' if f.status == 'persisting' else '新規'} L{f.line} {f.category}: {_squeeze(f.excerpt)[:60]}"
        for f in findings
    ])
    summary.append(f"lint 新規 {len(findings) - old} 残り {old}")

    cands = find_candidates(text)
    print(f"\n[呼び名と動詞] 読み手の分野の呼び名か、何が起きるか分かる動詞か。候補 {len(cands)}")
    _print_rows([f"L{c['line']} {c['word']}: {c['text'][:60]}" for c in cands])
    summary.append(f"呼び名と動詞 {len(cands)}")

    if original is not None:
        words = new_items(original, text)
        print(f"\n[元にない語] 直した文書にだけある数値、固有名詞、英字の語 {len(words)}")
        _print_rows([f"{w}: " + ", ".join(f"L{no}" for no, _ in locate(text, w)[:3]) for w in words])
        summary.append(f"元にない語 {len(words)}")

    fmt = check_format(text)
    print(f"\n[整形] {len(fmt)}")
    _print_rows([f"L{no} {name}: {ex}" for no, name, ex in fmt])
    summary.append(f"整形 {len(fmt)}")

    print("\n=== まとめ: " + " / ".join(summary) + " ===")
    if original is not None:
        print("普通の名詞で足した細部、確信の度合いの変化、発言者の入れ替えは検出できない。元の文書と並べて目で確かめる")
