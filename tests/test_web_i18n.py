"""The interface language files (web/i18n/*.ftl, Project Fluent) must cover every string the page
shows.

en.ftl is the source text, including the engine messages (eng__*, written from src/*.c by
scripts/build_engine_msgs.py) and the library catalogue text (cat__*, by
scripts/build_catalog_msgs.py). Every other language has exactly its ids, with the same
variables, markup and entities in every message and plural form, so a translation can never drop
a value or break a link. Text written in the page markup must equal its English message, every
key the scripts ask for must exist, and the .ftl.js scripts the pages load must match their .ftl.
"""
import html
import re
import subprocess
import sys
from pathlib import Path

import pytest
from fluent.syntax import FluentParser, ast

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
I18N = WEB / "i18n"
PAGES = ["index.html", "library.html"]
# keys built at run time from a fixed list (an id, a stage index, a step number)
DYNAMIC = ("guide.", "tip.", "lib.kind.", "lib.shelf.", "lib.stage.", "meas.kind.", "v3.coarse", "v3.refined")
BUILDERS = ["build_i18n.py", "build_engine_msgs.py", "build_catalog_msgs.py"]


def key_of(fid):
    return fid.replace("__", ".")


def flat(pattern):
    """A Fluent pattern as plain text with {name} for each variable."""
    out = []
    for el in pattern.elements:
        if isinstance(el, ast.TextElement):
            out.append(el.value)
        elif isinstance(el.expression, ast.StringLiteral):
            out.append(el.expression.parse()["value"])
        elif isinstance(el.expression, ast.VariableReference):
            out.append("{%s}" % el.expression.id.name)
        else:
            raise AssertionError(f"unexpected Fluent expression {type(el.expression).__name__}")
    return "".join(out)


def forms(msg):
    """{plural category or "": text} of one message; a count's message is one select on $n."""
    els = msg.value.elements
    if len(els) == 1 and isinstance(els[0], ast.Placeable) and isinstance(els[0].expression, ast.SelectExpression):
        sel = els[0].expression
        assert isinstance(sel.selector, ast.VariableReference) and sel.selector.id.name == "n", msg.id.name
        assert [v.key.name for v in sel.variants if v.default] == ["other"], f"{msg.id.name}: [other] is the default"
        return {v.key.name: flat(v.value) for v in sel.variants}
    return {"": flat(msg.value)}


def load(path):
    res = FluentParser(with_spans=False).parse(path.read_text(encoding="utf-8"))
    junk = [e.content for e in res.body if isinstance(e, ast.Junk)]
    assert not junk, f"{path.name} does not parse: {junk[0][:200]}"
    msgs = {}
    for e in res.body:
        if isinstance(e, ast.Message):
            assert e.id.name not in msgs, f"{path.name}: {e.id.name} twice"
            assert not e.attributes, f"{path.name}: {e.id.name} has attributes the page never reads"
            msgs[e.id.name] = forms(e)
        else:
            assert isinstance(e, (ast.Comment, ast.GroupComment, ast.ResourceComment)), f"{path.name}: {type(e).__name__}"
    return msgs


FILES = {p.stem: load(p) for p in sorted(I18N.glob("*.ftl"))}
EN = FILES["en"]
# the English text of every message that is not a count, by page key
EN_TEXT = {key_of(i): f[""] for i, f in EN.items() if "" in f}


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


def test_ids_map_one_to_one_onto_page_keys():
    # pd.endA <-> pd__endA works both ways only if no key part starts or ends with "_" or holds "__"
    for fid in EN:
        assert all(p and p[0] != "_" and p[-1] != "_" for p in fid.split("__")), fid


@pytest.mark.parametrize("code", [c for c in FILES if c != "en"])
def test_translation_has_every_id_with_the_same_variables_and_markup(code):
    msgs = FILES[code]
    assert sorted(set(EN) - set(msgs)) == [], f"{code}.ftl is missing ids"
    assert sorted(set(msgs) - set(EN)) == [], f"{code}.ftl has ids en.ftl does not"
    for fid, en in EN.items():
        tr = msgs[fid]
        assert ("" in tr) == ("" in en), f"{code} {fid}: a count in one language only"
        if "" not in en:
            assert "one" in tr and "other" in tr, f"{code} {fid}: needs [one] and *[other]"
        for cat, text in tr.items():
            # a plural form the English lacks (few, many) is held to the English [other]
            ref = en[cat] if cat in en else en["other"]
            assert placeholders(text) == placeholders(ref), f"{code} {fid} [{cat}]: variables differ"
            assert markup(text) == markup(ref), f"{code} {fid} [{cat}]: markup or entities differ"


def test_language_files_name_themselves():
    for code, msgs in FILES.items():
        tag = msgs["meta__tag"][""]
        assert re.fullmatch(r"[a-z]{2}(-[A-Z]{2})?", tag) and tag[:2] == code, f"{code}: meta__tag {tag!r}"
        assert msgs["meta__name"][""].strip(), code


def test_markup_text_equals_its_english_message():
    for page in PAGES:
        for key, text in markup_strings(page):
            assert key in EN_TEXT, f"{page}: {key} is not in en.ftl"
            assert EN_TEXT[key] == text, f"{page}: {key} differs from en.ftl"


def test_every_key_the_scripts_ask_for_exists():
    call = r"\b(?:i18n|tr|t|HI18N\.t)\(\s*'([a-z][\w-]*(?:\.[\w-]+)+)'"
    plural = r"\b(?:i18nN|trN|tn|HI18N\.tn)\(\s*'([a-z][\w-]*(?:\.[\w-]+)+)'"
    for name, src in scripts():
        for key in re.findall(call, src):
            assert key in EN_TEXT, f"{name}: no English for {key}"
        for key in re.findall(plural, src):
            fid = key.replace(".", "__")
            assert fid in EN and "" not in EN[fid], f"{name}: {key} needs a message that selects on $n"


def test_every_english_message_is_used():
    used = {k for _, src in scripts() for k in re.findall(r"""['"]([a-z][\w-]*(?:\.[\w-]+)+)['"]""", src)}
    used |= {k for p in PAGES for k, _ in markup_strings(p)}
    unused = [key_of(i) for i in EN if not i.startswith(("eng__", "cat__", "meta__"))
              and key_of(i) not in used and not key_of(i).startswith(DYNAMIC)]
    assert unused == []


def test_both_pages_load_fluent_and_every_language_before_translating():
    codes = sorted(FILES)
    for page in PAGES:
        src = (WEB / page).read_text(encoding="utf-8")
        head = src.index("</head>")
        fluent, core = src.index('src="./vendor/fluent/fluent-bundle.js"'), src.index('src="./i18n.js"')
        assert fluent < core < head, f"{page}: Fluent, then i18n.js, in the head"
        loaded = re.findall(r'<script src="\./i18n/(\w+)\.ftl\.js"></script>', src)
        assert sorted(loaded) == codes and loaded[0] == "en", f"{page}: load en.ftl.js first, then every language"
        apply = src.index("HI18N.apply()")
        assert all(src.index(f'src="./i18n/{c}.ftl.js"') < apply for c in loaded)
        assert apply < src.index('src="./refs.js"'), f"{page}: translate before citations are numbered"


@pytest.mark.parametrize("script", BUILDERS)
def test_generated_text_is_current(script):
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / script), "--check"],
                       cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_numbers_are_not_localized():
    # data on screen and in exports keeps the decimal point and no digit grouping in every language
    for name, src in scripts():
        assert "toLocaleString(" not in src and "Intl.NumberFormat" not in src, name
    for path in I18N.glob("*.ftl"):
        text = re.sub(r"(?m)^#.*$", "", path.read_text(encoding="utf-8"))
        assert not re.search(r"\b(NUMBER|DATETIME)\(", text), f"{path.name}: Fluent would format a number for the locale"
    # Fluent writes a number argument the locale's way unless i18n.js hands it over as written,
    # and wraps every variable in direction marks unless told not to
    core = (WEB / "i18n.js").read_text(encoding="utf-8")
    assert "useIsolating: false" in core, "Fluent's direction marks would land in file names and exports"
    assert re.search(r"class Plain extends FluentNumber[\s\S]*?toString\(\) \{ return this\.shown; \}", core)
