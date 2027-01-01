"""Write the library catalogue text into web/i18n/en.ftl, so the Database library can show it in
the interface language.

The catalogue is written in English where it is kept: titles and blurbs of the shipped
databases in data/databases.toml, of the announced systems in scripts/library.toml, and the
ORCHID cautions that scripts/import_orchid.py writes into web/orchid/catalog.json. This script
collects those texts, turns the numbers in a caution into Fluent variables { $num1 },
{ $num2 }, ..., and gives each text an id cat__<hash> that fr.ftl and de.ftl translate. A
title that is only a formula (Na2O-SiO2) has nothing to translate and is left out. The notes
ORCHID quotes from each dataset file are the dataset author's own words and stay as written,
like the citations. web/i18n.js matches a catalogue text against these English texts.

    python scripts/build_catalog_msgs.py          # rewrite the catalogue group of en.ftl
    python scripts/build_catalog_msgs.py --check  # exit 1 if it is stale (the test runs this)
"""
import hashlib
import json
import re
import sys
import tomllib
from pathlib import Path

import build_i18n

ROOT = Path(__file__).resolve().parents[1]
GROUP = "Library catalogue"
NUM = r"(-?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)"
WORDS = re.compile(r"[a-z]{3,}")


def texts():
    seen = {}
    registry = tomllib.loads((ROOT / "data" / "databases.toml").read_text(encoding="utf-8"))
    shelf = tomllib.loads((ROOT / "scripts" / "library.toml").read_text(encoding="utf-8"))
    for e in [d for d in registry.get("database", []) if d.get("card")] + shelf.get("system", []):
        for s in (e["title"], e["blurb"], e.get("stage_label")):
            if s and WORDS.search(s):
                seen.setdefault(s, False)
    orchid = ROOT / "web" / "orchid" / "catalog.json"
    if orchid.exists():
        for d in json.loads(orchid.read_text(encoding="utf-8"))["datasets"]:
            for s in d["caution"]:
                seen.setdefault(s, True)
    return seen.items()


def template(s, numbers):
    """In a caution the numbers become {1}, {2}, ...; a title or blurb is matched as it stands,
    so the digits of its formulas stay put."""
    if not numbers:
        return s
    parts, pos, k = [], 0, 0
    for m in re.finditer(NUM, s):
        k += 1
        parts.append(s[pos:m.start()] + "{%d}" % k)
        pos = m.end()
    parts.append(s[pos:])
    return "".join(parts)


def catalogue():
    rows = {}
    for s, numbers in texts():
        text = template(s, numbers)
        key = "cat." + hashlib.sha1(text.encode()).hexdigest()[:10]
        rows.setdefault(key, (key, text))
    return sorted(rows.values(), key=lambda r: (-len(r[1]), r[0]))


def entries():
    return [build_i18n.message(key, text, lambda n: "num" + n) for key, text in catalogue()]


def main():
    if "--check" in sys.argv:
        if not build_i18n.section_current("en", GROUP, entries()):
            print("the catalogue text in web/i18n/en.ftl is out of date; run python scripts/build_catalog_msgs.py")
            sys.exit(1)
        print("the catalogue text in web/i18n/en.ftl is current")
        return
    path, text = build_i18n.write_section("en", GROUP, entries())
    path.write_text(text, encoding="utf-8", newline="\n")
    print("wrote", len(entries()), "catalogue texts into", path.relative_to(ROOT))
    build_i18n.main()


if __name__ == "__main__":
    main()
