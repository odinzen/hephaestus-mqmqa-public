"""The interface language tables (web/i18n/) must cover every string the page shows.

en.js is the source text. Every other table has exactly its keys plus the engine messages
(eng.*, catalogued in web/i18n/engine.js from src/*.c) and the library catalogue text (cat.*,
in web/i18n/catalog.js), with the same placeholders, markup and entities, so a translation can never drop a value or break a link. Text written in the page
markup must equal its en.js entry, and every key the scripts ask for must exist.
"""
import html
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
PAGES = ["index.html", "library.html"]
# keys built at run time from a fixed list (an id, a stage index, a step number)
DYNAMIC = ("guide.", "tip.", "lib.kind.", "lib.shelf.", "lib.stage.", "meas.kind.", "v3.coarse", "v3.refined")


def table(path):
    m = re.search(r"HI18N\.add\('(\w+)', '([^']+)', (\{.*\})(?:, '[a-z]{2}-[A-Z]{2}')?\);\s*$",
                  path.read_text(encoding="utf-8"), re.S)
    assert m, f"{path.name} does not register a table"
    return m.group(1), m.group(2), json.loads(m.group(3))


GENERATED = {"engine.js": "build_engine_msgs.py", "catalog.js": "build_catalog_msgs.py"}


def generated(name):
    return {k: t for k, t, _ in (json.loads(l.strip().rstrip(","))
            for l in (WEB / "i18n" / name).read_text(encoding="utf-8").splitlines()
            if re.match(r'\s*\["(eng|cat)\.', l))}


TABLES = {p.stem: table(p) for p in sorted((WEB / "i18n").glob("*.js")) if p.name not in GENERATED}
EN = TABLES["en"][2]
ENGINE = generated("engine.js")
CATALOG = generated("catalog.js")


def placeholders(s):
    return sorted(re.findall(r"\{\w+\}", s))


def markup(s):
    return sorted(re.findall(r"</?[a-zA-Z][^>]*>|&\w+;", s))


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def inner(src, end, name):
    depth, i, pat = 1, end, re.compile(r"<(/?)%s\b[^>]*>" % re.escape(name), re.I)
    while True:
        m = pat.search(src, i)
        assert m, f"unclosed <{name}>"
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return src[end:m.start()]
        i = m.end()


def markup_strings(page):
    """(key, English) of every data-i18n, data-i18n-html and data-i18n-attr in a page."""
    src = (WEB / page).read_text(encoding="utf-8")
    src = re.sub(r"<script\b.*?</script>|<!--.*?-->", lambda m: " " * len(m.group(0)), src, flags=re.S)
    for m in re.finditer(r"<([a-zA-Z][\w-]*)\b([^>]*\bdata-i18n[^>]*)>", src):
        name = m.group(1).lower()
        attrs = {a.group(1): html.unescape(a.group(2) if a.group(2) is not None else a.group(3))
                 for a in re.finditer(r"([\w:-]+)\s*=\s*(?:\"([^\"]*)\"|'([^']*)')", m.group(2))}
        if "data-i18n" in attrs:
            body = inner(src, m.end(), name)
            assert not re.search(r"<[a-zA-Z]", body), f"{attrs['data-i18n']}: data-i18n would erase child elements"
            yield attrs["data-i18n"], norm(html.unescape(body))
        if "data-i18n-html" in attrs:
            yield attrs["data-i18n-html"], norm(inner(src, m.end(), name))
        for pair in filter(None, attrs.get("data-i18n-attr", "").split(";")):
            at, key = (x.strip() for x in pair.split(":", 1))
            assert at in attrs, f"{key}: no {at} attribute to keep the English in"
            yield key, norm(attrs[at])


def scripts():
    for p in [WEB / f for f in PAGES] + sorted(WEB.glob("*.js")):
        if p.name not in ("sw.js", "hephaestus.js", "references.js"):
            yield p.name, p.read_text(encoding="utf-8")


@pytest.mark.parametrize("code", [c for c in TABLES if c != "en"])
def test_translation_has_every_key_with_the_same_placeholders_and_markup(code):
    strings = TABLES[code][2]
    want = dict(EN, **ENGINE, **CATALOG)
    assert sorted(set(want) - set(strings)) == [], f"{code} is missing keys"
    assert sorted(set(strings) - set(want)) == [], f"{code} has keys en.js, the engine and the catalogue do not"
    for key, en in want.items():
        assert placeholders(strings[key]) == placeholders(en), f"{code} {key}: placeholders differ"
        assert markup(strings[key]) == markup(en), f"{code} {key}: markup or entities differ"


def test_english_table_has_no_engine_or_catalogue_keys():
    # their English is the message or catalogue text itself; only translations carry these keys
    assert not [k for k in EN if k.startswith(("eng.", "cat."))]
    assert ENGINE and CATALOG


def test_markup_text_equals_its_english_entry():
    for page in PAGES:
        for key, text in markup_strings(page):
            assert key in EN, f"{page}: {key} is not in en.js"
            assert EN[key] == text, f"{page}: {key} differs from en.js"


def test_every_key_the_scripts_ask_for_exists():
    call = r"\b(?:i18n|tr|t|HI18N\.t)\(\s*'([a-z][\w-]*(?:\.[\w-]+)+)'"
    plural = r"\b(?:i18nN|trN|tn|HI18N\.tn)\(\s*'([a-z][\w-]*(?:\.[\w-]+)+)'"
    for name, src in scripts():
        for key in re.findall(call, src):
            assert key in EN, f"{name}: no English for {key}"
        for key in re.findall(plural, src):
            assert key + ".one" in EN and key + ".other" in EN, f"{name}: {key} needs .one and .other"


def test_every_english_entry_is_used():
    used = {k for _, src in scripts() for k in re.findall(r"""['"]([a-z][\w-]*(?:\.[\w-]+)+)['"]""", src)}
    used |= {k for p in PAGES for k, _ in markup_strings(p)}
    unused = [k for k in EN if k not in used and re.sub(r"\.(one|other)$", "", k) not in used
              and not k.startswith(DYNAMIC)]
    assert unused == []


def test_both_pages_load_every_table_before_translating():
    tables = sorted(p.name for p in (WEB / "i18n").glob("*.js") if p.name not in GENERATED)
    for page in PAGES:
        src = (WEB / page).read_text(encoding="utf-8")
        assert src.index('src="./i18n.js"') < src.index("</head>"), f"{page}: i18n.js belongs in the head"
        loaded = re.findall(r'<script src="\./i18n/(\w+\.js)"></script>', src)
        assert sorted(set(loaded) - set(GENERATED)) == tables, f"{page}: load every table in web/i18n"
        assert "catalog.js" in loaded, f"{page}: shows catalogue text, so it needs catalog.js"
        assert loaded[0] == "en.js"
        apply = src.index("HI18N.apply()")
        assert all(src.index(f'src="./i18n/{t}"') < apply for t in loaded)
        assert apply < src.index('src="./refs.js"'), f"{page}: translate before citations are numbered"


@pytest.mark.parametrize("script", sorted(GENERATED.values()))
def test_generated_catalogues_are_current(script):
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / script), "--check"],
                       cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_numbers_are_not_localized():
    # data on screen and in exports keeps the decimal point and no digit grouping in every language
    for name, src in scripts():
        assert "toLocaleString(" not in src and "Intl.NumberFormat" not in src, name
