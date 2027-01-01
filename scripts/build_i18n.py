"""Turn the interface text in web/i18n/*.ftl (Project Fluent) into the scripts the pages load.

The .ftl files are the source translators edit, one per language: en.ftl (English), fr.ftl
(Canadian French) and de.ftl (German). The pages translate while they load, before any request
could come back, so each file is also written as web/i18n/<lang>.ftl.js, a script holding the
same Fluent text verbatim for web/i18n.js to parse with Fluent's own FluentResource. Run this
after editing an .ftl file; tests/test_web_i18n.py fails while a script is out of date.

Keys and ids. The page scripts ask for keys such as pd.endA or lib.shelf.in_progress; the
Fluent id is the key with each dot written as a double underscore (pd__endA,
lib__shelf__in_progress). No key part starts or ends with an underscore or contains two in a
row, so the mapping is one to one (the test checks this). A placeholder {name} of the page
scripts is the Fluent variable { $name }.

The other two builders write the English of the engine messages and of the library catalogue
into en.ftl through write_section() here.

    python scripts/build_i18n.py          # rewrite web/i18n/*.ftl.js
    python scripts/build_i18n.py --check  # exit 1 if one is out of date
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
I18N = ROOT / "web" / "i18n"
PLACEHOLDER = re.compile(r"\{(\w+)\}")


def fluent_id(key):
    return key.replace(".", "__")


def page_key(fid):
    return fid.replace("__", ".")


def _text(s):
    """Plain text as Fluent text: braces become string literals."""
    return re.sub(r"[{}]", lambda m: '{"%s"}' % m.group(0), s)


def pattern(value, var=lambda name: name):
    """A string with {name} placeholders as a Fluent pattern, written after "id =".

    var maps a placeholder name to its Fluent variable name. Leading and trailing spaces and
    line breaks, which Fluent would trim, are kept as string literals; a value with inner line
    breaks becomes an indented block.
    """
    if value == "":
        return ' {""}'
    out, pos = [], 0
    for m in PLACEHOLDER.finditer(value):
        out.append(_text(value[pos:m.start()]))
        out.append("{ $%s }" % var(m.group(1)))
        pos = m.end()
    out.append(_text(value[pos:]))
    s = "".join(out)
    lead = re.match(r"[ \n]*", s).group(0)
    trail = re.search(r"[ \n]*$", s[len(lead):]).group(0)
    core = s[len(lead):len(s) - len(trail)]
    lit = lambda ws: "".join('{" "}' if c == " " else '{"\\u000A"}' for c in ws)
    if "\n" not in core:
        return " " + lit(lead) + core + lit(trail)
    lines = core.split("\n")
    if any(l[:1] in (" ", "[", "*", ".") for l in lines[1:]):
        raise ValueError(f"cannot write this line start in a Fluent block: {value!r}")
    lines[0] = lit(lead) + lines[0]
    lines[-1] += lit(trail)
    return "\n" + "\n".join("    " + l if l else "" for l in lines)


def message(key, value, var=lambda name: name):
    return fluent_id(key) + " =" + pattern(value, var)


def plural(key, forms):
    """forms maps a CLDR plural category (one, other, ...) to its text; other is the default."""
    lines = [fluent_id(key) + " =", "    { $n ->"]
    for cat, text in forms.items():
        star = "*" if cat == "other" else " "
        body = pattern(text)
        if body.startswith("\n"):
            raise ValueError(f"{key}.{cat}: a plural form must be one line")
        lines.append(f"       {star}[{cat}]{body}")
    lines.append("    }")
    return "\n".join(lines)


def read(path):
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def write_section(code, title, entries):
    """Replace the group "## <title>..." of <code>.ftl (up to the next group or the end)."""
    path = I18N / f"{code}.ftl"
    text = read(path)
    head = next((l for l in text.split("\n") if l.startswith("## " + title)), None)
    if head is None:
        raise ValueError(f"{path.name} has no group comment starting '## {title}'")
    start = text.index(head)
    nxt = re.search(r"^## ", text[start + len(head):], re.M)
    end = start + len(head) + nxt.start() if nxt else len(text)
    body = head + "\n\n" + "\n".join(entries) + "\n" + ("\n" if nxt else "")
    return path, text[:start] + body + text[end:]


def section_current(code, title, entries):
    path, text = write_section(code, title, entries)
    return read(path) == text


def script(code):
    src = read(I18N / f"{code}.ftl")
    return (f"/* Generated from {code}.ftl by scripts/build_i18n.py; edit {code}.ftl, not this file. */\n"
            f"HI18N.addFtl('{code}', {json.dumps(src, ensure_ascii=False)});\n")


def languages():
    return sorted(p.stem for p in I18N.glob("*.ftl"))


def main():
    stale = []
    for code in languages():
        out = I18N / f"{code}.ftl.js"
        text = script(code)
        if "--check" in sys.argv:
            if not out.exists() or read(out) != text:
                stale.append(out.name)
        else:
            out.write_text(text, encoding="utf-8", newline="\n")
            print("wrote", out.relative_to(ROOT))
    if stale:
        print("out of date:", ", ".join(stale), "- run python scripts/build_i18n.py")
        sys.exit(1)
    if "--check" in sys.argv:
        print("web/i18n/*.ftl.js are current")


if __name__ == "__main__":
    main()
