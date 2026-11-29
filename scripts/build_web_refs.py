"""Build web/references.js, the literature the web pages cite.

A source that the manuscript's reference list holds (exported from the Zotero collection
Hephaestus-JORS) takes that entry; its DOI record is fetched too, and the first author, year,
volume and first page must agree, or the build stops. A source the list does not hold is
formatted from its DOI record. Records come from doi.org as CSL-JSON, which serves Crossref
and DataCite (Zenodo) DOIs alike; no entry is typed. The pages number the entries
themselves, in order of first appearance (web/refs.js).

    python scripts/build_web_refs.py
"""
import datetime
import html
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANUSCRIPT = ROOT / "paper" / "Bustamante_Hephaestus_JORS_manuscript.md"
OUT = ROOT / "web" / "references.js"
PAGES = [ROOT / "web" / "index.html", ROOT / "web" / "library.html"]

# key -> DOI, or the start of the manuscript entry for a source without one
REFS = {
    "andersson2002": "10.1016/S0364-5916(02)00037-8",      # Thermo-Calc
    "sundman2015": "10.1186/s40192-014-0029-1",            # OpenCalphad
    "otis2017": "10.5334/jors.140",                        # pycalphad
    "piro2013": "10.1016/j.commatsci.2012.09.011",         # Thermochimica
    "eriksson1990": "10.1007/BF02670272",                  # ChemSage
    "sundman2025": "10.1016/j.calphad.2025.102849",        # XTDB
    "bowen1935": "10.2475/ajs.s5-29.170.151",
    "zaitsev1997": "10.1039/a700511c",                     # Knudsen effusion silica activities
    "kay1960": "10.1039/tf9605601372",                     # gas-slag silica activities
    "mcbride2002": "McBride BJ, Zehe MJ, Gordon S.",       # NASA Glenn coefficients
    "smith1999": "Smith GP, Golden DM, Frenklach M",       # GRI-Mech 3.0
    "goodwin2025": "10.5281/zenodo.17620923",              # Cantera
    "peng1976": "10.1021/i160057a011",
    "he2021": "10.1016/j.calphad.2021.102250",
    "ngai1981": "10.1016/0364-5916(81)90009-2",
    "wilson2026": "10.5334/jors.685",                      # MOLTSA
    "tiesinga2021": "10.1103/RevModPhys.93.025010",        # CODATA 2018
    "dinsdale1991": "10.1016/0364-5916(91)90030-N",        # SGTE unary data
    "lambotte2011": "10.1016/j.jct.2011.05.038",
    "hallstedt2025": "10.1016/j.calphad.2025.102833",
    "arroyave2026": "10.5281/zenodo.23736065",             # ORCHID
    "stull1947": "10.1021/ie50448a022",
    "chase1998": "Chase MW. NIST-JANAF",                   # NIST-JANAF tables, no DOI
}
# DOI records known to be wrong, where the Zotero entry is right and the author check is skipped
REGISTRY_ERRORS = {
    "ngai1981": 'the record puts middle names in the family field ("T. Leo Ngai", "Y. Austin Chang")',
}

SUB = str.maketrans("0123456789+-", "₀₁₂₃₄₅₆₇₈₉₊₋")
SUP = str.maketrans("0123456789+-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻")


def plain(s):
    """Manuscript markup (~sub~, ^sup^) as Unicode, so one string serves the list and tooltips."""
    s = re.sub(r"~([0-9+\-]+)~", lambda m: m.group(1).translate(SUB), s)
    s = re.sub(r"\^([0-9+\-]+)\^", lambda m: m.group(1).translate(SUP), s)
    return re.sub(r"\s+", " ", s.replace("~", "").replace("^", "")).strip()


def manuscript_entries():
    text = MANUSCRIPT.read_text(encoding="utf-8")
    out = []
    for m in re.finditer(r"^\[(\d+)\] (.+)$", text, flags=re.M):
        body = m.group(2).strip()
        d = re.search(r"https://doi\.org/(\S+)$", body)
        out.append((body, d.group(1).lower() if d else None))
    return out


def record(doi):
    req = urllib.request.Request("https://doi.org/" + doi,
                                 headers={"Accept": "application/vnd.citationstyles.csl+json",
                                          "User-Agent": "hephaestus-web-refs/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def initials(given):
    return "".join(p[0] for p in re.split(r"[\s.\-]+", given or "") if p)


def clean(s):
    if isinstance(s, list):
        s = s[0] if s else ""
    s = re.sub(r"\s*<sub>\s*([^<]*?)\s*</sub>", lambda m: m.group(1).translate(SUB), html.unescape(s or ""))
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s)).strip()


def fmt(m):
    """Vancouver, as the manuscript list: authors (six, then et al.). Title. Journal.
    Year;Volume(Issue):Pages."""
    names = [(a.get("family") or a.get("literal") or "") + (" " + initials(a.get("given")) if a.get("given") else "")
             for a in m.get("author", [])]
    authors = ", ".join(names[:6]) + (", et al." if len(names) > 6 else ".") if names else ""
    year = m.get("issued", {}).get("date-parts", [[None]])[0][0]
    cont = clean(m.get("container-title")) or clean(m.get("publisher"))
    vol, iss, pages = m.get("volume"), m.get("issue"), m.get("page") or m.get("article-number")
    tail = f"{year}"
    if vol:
        tail += f";{vol}" + (f"({iss})" if iss else "") + (f":{pages}" if pages else "")
    return f"{authors} {clean(m['title'])}. {cont}. {tail}."


def check(key, m, body):
    """First author, year, volume and first page of the record against the Zotero entry."""
    first = (m.get("author") or [{}])[0].get("family", "")
    year = str(m.get("issued", {}).get("date-parts", [[None]])[0][0])
    problems = []
    if key not in REGISTRY_ERRORS and first and not body.startswith(first.split()[0]):
        problems.append(f"first author {first!r}")
    if year not in body:
        problems.append(f"year {year}")
    if m.get("volume") and str(m["volume"]) not in body:
        problems.append(f"volume {m['volume']}")
    page = str(m.get("page") or "").split("-")[0]
    if page and page not in body:
        problems.append(f"first page {page}")
    if problems:
        sys.exit(f"{key}: the DOI record and the Zotero entry disagree on {', '.join(problems)}:\n  {body}")


def cited_keys():
    """Keys the pages cite, read the way tests/test_web_refs.py reads them. A page that lacks a
    feature (the public build has no chi menu) leaves its source out of the list."""
    keys = set()
    for page in PAGES:
        src = page.read_text(encoding="utf-8")
        keys |= {k.strip() for g in re.findall(r'data-ref=\\?"([^"\\]+)\\?"', src) for k in g.split(",")}
        keys |= set(re.findall(r"Refs\.cite\('([^']+)'\)", src))
    return keys


def main():
    entries = manuscript_entries()
    cited = cited_keys()
    if cited - set(REFS):
        sys.exit(f"cited but missing from REFS: {sorted(cited - set(REFS))}")
    refs = {}
    for key, src in REFS.items():
        if key not in cited:
            print(f"{key}: not cited on these pages, left out")
            continue
        if not src.startswith("10."):                   # no DOI: the Zotero entry as it stands
            body = next(b for b, _ in entries if b.startswith(src))
            url = re.search(r"(https?://\S+)$", body)
            refs[key] = {"text": plain(re.sub(r"\s*(?:Available from|DOI): https?://\S+$", "", body)),
                         "url": url.group(1) if url else None}
            print(f"{key}: Zotero entry, no DOI")
            continue
        m = record(src)
        doi = m["DOI"].lower()
        body = next((b for b, d in entries if d == doi), None)
        if body is None:
            refs[key] = {"text": fmt(m), "url": "https://doi.org/" + doi}
            print(f"{key}: {doi} formatted from the DOI record (not in the Zotero list)")
        else:
            check(key, m, body)
            refs[key] = {"text": plain(re.sub(r"\s*DOI: https?://\S+$", "", body)), "url": "https://doi.org/" + doi}
            note = f"; {REGISTRY_ERRORS[key]}" if key in REGISTRY_ERRORS else ""
            print(f"{key}: {doi} Zotero entry, checked against the DOI record{note}")
    stamp = datetime.date.today().isoformat()
    OUT.write_text("// Generated by scripts/build_web_refs.py on " + stamp + "; do not edit.\n"
                   "window.REFERENCES = " + json.dumps(refs, ensure_ascii=False, indent=1) + ";\n",
                   encoding="utf-8", newline="\n")
    print(f"wrote {OUT} ({len(refs)} entries)")


if __name__ == "__main__":
    main()
