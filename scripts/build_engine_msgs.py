"""Write the engine messages into web/i18n/en.ftl, so the page can show them in the interface
language.

The C engine reports errors and notes in English. Rather than thread a language through
the engine, the page matches each message against the engine's own message texts, read
here from the string literals in src/*.c, and shows the translation the language's .ftl file
gives under the same id (eng__<hash>). A printf conversion becomes a Fluent variable named
for what it matches, numbered in order: { $text1 } (any text, itself translated when it is an
engine phrase), { $num2 } (a number), { $int3 } (an integer), { $uint1 } (a count) or
{ $char1 } (one character). web/i18n.js rebuilds the matching pattern from the English text,
trying the messages in the order written: the longest fixed text first, so a specific message
wins over a looser one it also matches. A message with no match is shown as the engine wrote
it, so a new C message shows in English until fr.ftl and de.ftl translate it;
tests/test_web_i18n.py fails until every language has every id.

    python scripts/build_engine_msgs.py          # rewrite the engine group of en.ftl
    python scripts/build_engine_msgs.py --check  # exit 1 if it is stale (the test runs this)
"""
import hashlib
import re
import sys
from pathlib import Path

import build_i18n

ROOT = Path(__file__).resolve().parents[1]
GROUP = "Engine messages"

# Messages assembled in pieces, which no single literal spells out.
EXTRA = ["its constants disagree (%s)", "R = %.10g, %s%s%s"]
# Text the writers put into converted files (and the reader looks for), never shown as a message.
FILE_TEXT = {"Converted to ChemSage .dat by Hephaestus",
             "Converting a database does not change its license; the license of the source data applies."}

SPEC = re.compile(r"%[-+ #0]*(?:\*|\d+)?(?:\.(?:\*|\d+))?(?:hh|h|ll|l|z|j|t|L)?([diouxXeEfgGcsp%])")
TYPED = {"d": "int", "i": "int", "u": "uint", "c": "char"}


def literals(src):
    """String literals outside comments, with adjacent literals joined as C joins them."""
    out, cur, last_end, i, n = [], None, -1, 0, len(src)
    while i < n:
        if src.startswith("/*", i):
            i = src.index("*/", i) + 2
            continue
        if src.startswith("//", i):
            i = src.index("\n", i)
            continue
        c = src[i]
        if c == "'":
            j = i + 1
            while src[j] != "'":
                j += 2 if src[j] == "\\" else 1
            i = j + 1
            continue
        if c == '"':
            j, buf = i + 1, []
            while src[j] != '"':
                step = 2 if src[j] == "\\" else 1
                buf.append(src[j:j + step])
                j += step
            text = "".join(buf)
            if cur is not None and not src[last_end:i].strip():
                cur += text
            else:
                if cur is not None:
                    out.append(cur)
                cur = text
            last_end = i = j + 1
            continue
        i += 1
    if cur is not None:
        out.append(cur)
    return out


def unescape(s):
    return s.replace('\\"', '"').replace("\\\\", "\\")


def is_message(s):
    """Words a person reads, not file text the writers emit or a bare format."""
    if "\\n" in s or "\\t" in s or s[:1] in "$< " or "*" in s or re.match(r"[A-Z]+\(", s):
        return False
    words = re.sub(SPEC, "", s)
    return bool(re.search(r"[a-z]{2,} [a-z]+|[a-z]+ [a-z]{2,}", s) or (SPEC.search(s) and re.search(r"[a-z]{2,}", words)))


def template(fmt):
    """English text with {1}, {2}... and the kind of value each placeholder stands for."""
    parts, kinds, k, pos, prev_spec_end = [], [], 0, 0, None
    for m in SPEC.finditer(fmt):
        lit = fmt[pos:m.start()]
        conv = m.group(1)
        if conv == "%":
            parts.append(lit + "%")
            pos = m.end()
            continue
        if not lit and prev_spec_end == m.start() and k:
            pos = prev_spec_end = m.end()   # %s%s runs read as one argument
            kinds[-1] = "text"
            continue
        k += 1
        parts.append(lit + "{%d}" % k)
        kinds.append(TYPED.get(conv, "num" if conv in "eEfgG" else "text"))
        pos = prev_spec_end = m.end()
    parts.append(fmt[pos:])
    return "".join(parts), kinds


def catalogue():
    seen = {}
    for f in sorted((ROOT / "src").glob("*.c")):
        for s in literals(f.read_text(encoding="utf-8")):
            s = unescape(s)
            if is_message(s) and s not in FILE_TEXT:
                seen.setdefault(s, None)
    for s in EXTRA:
        seen.setdefault(s, None)
    rows = {}
    for fmt in seen:
        text, kinds = template(fmt)
        key = "eng." + hashlib.sha1(text.encode()).hexdigest()[:10]
        rows.setdefault(key, (key, text, kinds))
    # longest literal text first: a specific message wins over a looser one it also matches
    return sorted(rows.values(), key=lambda r: (-len(re.sub(r"\{\d+\}", "", r[1])), r[0]))


def entries():
    return [build_i18n.message(key, text, lambda n, kinds=kinds: kinds[int(n) - 1] + n)
            for key, text, kinds in catalogue()]


def main():
    if "--check" in sys.argv:
        if not build_i18n.section_current("en", GROUP, entries()):
            print("the engine messages in web/i18n/en.ftl are out of date; run python scripts/build_engine_msgs.py")
            sys.exit(1)
        print("the engine messages in web/i18n/en.ftl are current")
        return
    path, text = build_i18n.write_section("en", GROUP, entries())
    path.write_text(text, encoding="utf-8", newline="\n")
    print("wrote", len(entries()), "engine messages into", path.relative_to(ROOT))
    build_i18n.main()


if __name__ == "__main__":
    main()
