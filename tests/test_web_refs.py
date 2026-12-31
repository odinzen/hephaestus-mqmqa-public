"""The web pages' citations (web/refs.js) point at entries of web/references.js, every entry is
cited somewhere, and the pages load the references before the script that numbers them."""
import json
import re
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "web"
PAGES = ["index.html", "library.html"]
# text built in script carries its citations in the language tables; every table cites the same
# keys as en.js (tests/test_web_i18n.py), so the English one stands for all
SOURCES = PAGES + ["i18n/en.js"]


def _references():
    text = (WEB / "references.js").read_text(encoding="utf-8")
    return json.loads(re.search(r"window\.REFERENCES = (\{.*\});", text, flags=re.S).group(1))


def _cited(page):
    src = (WEB / page).read_text(encoding="utf-8")
    keys = [k.strip() for g in re.findall(r'data-ref=\\?"([^"\\]+)\\?"', src) for k in g.split(",")]
    return keys + re.findall(r"Refs\.cite\('([^']+)'\)", src)


def test_every_citation_has_an_entry_and_every_entry_is_cited():
    refs = _references()
    cited = {k for page in SOURCES for k in _cited(page)}
    assert cited - set(refs) == set(), "cited but not in web/references.js"
    assert set(refs) - cited == set(), "in web/references.js but cited nowhere"
    for key, r in refs.items():
        assert r["text"].strip(), key
        assert r["url"] is None or r["url"].startswith(("https://doi.org/", "http")), key


def test_pages_load_the_references_before_numbering_them():
    for page in PAGES:
        src = (WEB / page).read_text(encoding="utf-8")
        a, b = src.index('src="./references.js"'), src.index('src="./refs.js"')
        assert a < b, page
        assert 'id="reflist"' in src, page
